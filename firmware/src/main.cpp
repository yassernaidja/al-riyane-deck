#include <Arduino.h>
#include <SPI.h>
#include <TFT_eSPI.h>
#include <XPT2046_Touchscreen.h>
#include <ArduinoJson.h>
#include <Preferences.h>
#include <esp_system.h>
#include "assets.h"
#include "deck_math.h"
#include "deck_text.h"

#ifndef DECK_VARIANT
#define DECK_VARIANT "cyd-ili9341"
#endif
constexpr char VERSION[]="1.1.0";
constexpr uint32_t CAL_VERSION=4;
constexpr uint32_t BACKGROUND=0x111114, SURFACE=0x19191E, PINK=0xE0465F, MUTED=0xA5A0AC;
constexpr int TOUCH_CS=33, TOUCH_IRQ=36, TOUCH_CLK=25, TOUCH_MOSI=32, TOUCH_MISO=39;
constexpr size_t LINE_LIMIT=8192;
constexpr uint32_t HOLD_MS=700, LINK_TIMEOUT=3500;
// Hold the board wide with the USB-C connector on the right. Rotation 2 is a
// 180° memory scan from rotation 0 and does not swap the axes. The driver
// still reports 240×320, so the page is forced to 320×240 after that scan.
// Boot clears all four rotations so a previous image cannot stay on the glass.
class DeckPanel : public TFT_eSPI {
public:
  void beginWide(){
    init();
    for(uint8_t r=0;r<4;++r){setRotation(r);fillScreen(TFT_BLACK);}
    setRotation(2);
    _width=320;_height=240;resetViewport();fillScreen(TFT_BLACK);
  }
};
DeckPanel tft;
SPIClass touchBus(VSPI);
XPT2046_Touchscreen touch(TOUCH_CS,TOUCH_IRQ);
Preferences prefs;
DynamicJsonDocument inputDoc(12288);
bool storageReady=false;

struct Tile {
  char label[40]="Button";
  char icon[16]="grid";
  char colorText[8]="#5A388C";
  uint32_t color=0x5A388C;
  uint8_t bitmap[128]{};
  bool custom=false;
};
Tile tiles[6];
char profileId[33]="creator", profileName[56]="Creator studio", bootId[17];
char uiLang[3]="en";
uint8_t brightness=85;
uint32_t seq=0,lastHost=0,lastPoll=0;
bool hostSeen=false,armed=false;
char lineBuffer[LINE_LIMIT+1];size_t lineLength=0;bool droppingLine=false;
DeckMath::Affine transform;
bool calibrated=false,calibrating=false,calTouch=false;
int calIndex=0,calSamples=0;long calX=0,calY=0;uint32_t calLastDown=0,calRetryAt=0;
DeckMath::Point calRaw[4];
const DeckMath::Point calTargets[4]={{20,48},{300,48},{20,217},{300,217}};
int pressed=-1;bool canceled=false,holdSent=false;uint32_t downSince=0,lastDown=0,bootDown=0;
bool bootHandled=false;

bool online(){return hostSeen&&uint32_t(millis()-lastHost)<LINK_TIMEOUT;}
uint16_t color(uint32_t value){return DeckMath::rgb565(value);}
uint32_t tinted(uint32_t rgb,float amount){
  uint32_t r=(((rgb>>16)&255)*amount)+17*(1-amount),g=(((rgb>>8)&255)*amount)+17*(1-amount),b=(rgb&255)*amount+20*(1-amount);
  return(r<<16)|(g<<8)|b;
}
void emitDoc(JsonDocument& doc){serializeJson(doc,Serial);Serial.write('\n');}
void reply(const char* type,const char* request=nullptr,const char* detail=nullptr){
  StaticJsonDocument<256> d;d["type"]=type;if(request)d["request"]=request;if(detail)d["detail"]=detail;emitDoc(d);
}
void hello(){
  StaticJsonDocument<384> d;d["type"]="hello";d["product"]="al-riyane-deck";d["protocol"]=1;
  d["version"]=VERSION;d["variant"]=DECK_VARIANT;d["boot"]=bootId;d["width"]=320;d["height"]=240;
  d["calibrated"]=calibrated;d["profile"]=profileId;emitDoc(d);
}
const uint8_t* builtin(const char* name){
  for(size_t i=0;i<DeckAssets::iconCount;++i)if(strcmp(name,DeckAssets::icons[i].name)==0)return DeckAssets::icons[i].bits;
  return nullptr;
}
bool validText(const char* s,size_t maxLen,bool id=false){
  if(!s)return false;size_t len=strlen(s);if(!len||len>maxLen)return false;
  for(size_t i=0;i<len;++i){unsigned char c=s[i];if(c<32||c>126)return false;if(id&&!isalnum(static_cast<unsigned char>(c))&&c!='_'&&c!='-')return false;}
  return true;
}
bool uiArabic(){return uiLang[0]=='a';}
const char* tr(const char* en,const char* ar){return uiArabic()?ar:en;}
bool drawnOnline=false,drawnArmed=false;
void drawHeader(){
  tft.fillRect(0,0,320,35,color(SURFACE));tft.setSwapBytes(true);
  const char* status=tr(online()?(armed?"ARMED":"PAUSED"):"OFFLINE",online()?(armed?"جاهز":"متوقف"):"غير متصل");
  uint32_t led=online()?(armed?0x73D6AC:0xF1BC68):MUTED;
  int width=deckMeasure(status);
  if(uiArabic()){
    tft.pushImage(288,3,28,28,DeckAssets::logo);
    deckText(tft,"AL-RIYANE DECK",280,1,TFT_WHITE,2);
    deckText(tft,profileName,280,17,color(MUTED),2);
    deckText(tft,status,8,9,color(led),0);
    tft.fillCircle(16+width,17,3,color(led));
  }else{
    tft.pushImage(4,3,28,28,DeckAssets::logo);
    deckText(tft,"AL-RIYANE DECK",38,1,TFT_WHITE,0);
    deckText(tft,profileName,38,17,color(MUTED),0);
    tft.fillCircle(312-width-8,17,3,color(led));
    deckText(tft,status,312,9,color(led),2);
  }
  drawnOnline=online();drawnArmed=armed;
}
void drawTile(int i,bool down=false){
  int x,y;DeckMath::keyRect(i,x,y);
  uint16_t bg=color(tinted(tiles[i].color,down?0.50f:0.14f));
  tft.fillRoundRect(x,y,96,79,5,bg);
  tft.drawRoundRect(x,y,96,79,5,color(down?0xAC85CE:0x343139));
  tft.drawFastHLine(x+10,y+74,76,color(tiles[i].color));
  const uint8_t* bits=tiles[i].custom?tiles[i].bitmap:builtin(tiles[i].icon);
  if(bits)tft.drawBitmap(x+32,y+17,bits,32,32,TFT_WHITE);
  deckText(tft,tiles[i].label,x+48,y+58,TFT_WHITE,1);
}
void drawDeck(){
  if(calibrating)return;
  tft.fillScreen(color(BACKGROUND));drawHeader();for(int i=0;i<6;++i)drawTile(i);
  const char* port=tr("USB SERIAL","منفذ USB");
  const char* gesture=tr("TAP / HOLD 0.7s","لمسة / تثبيت 0.7ث");
  deckText(tft,gesture,8,222,color(MUTED),0);
  deckText(tft,port,312,222,color(MUTED),2);
}
void setBrightness(){ledcWrite(0,map(brightness,0,100,0,255));}

bool applyConfig(JsonObject obj,bool persist){
  JsonArray arr=obj["buttons"].as<JsonArray>();
  const char* p=obj["profile"],*n=obj["name"];
  const char* lang=obj["lang"]|"en";
  if(!validText(p,32,true)||!deckAcceptText(n,18)||arr.size()!=6||!obj["brightness"].is<int>())return false;
  if(strcmp(lang,"en")&&strcmp(lang,"ar"))return false;
  int bright=obj["brightness"].as<int>();if(bright<15||bright>100)return false;
  Tile staged[6];
  for(int i=0;i<6;++i){
    JsonObject b=arr[i].as<JsonObject>();const char* label=b["label"],*icon=b["icon"],*col=b["color"];
    const char* bitmap=b["bitmap"]|"";
    if(!deckAcceptText(label,12)||!validText(icon,15)||!builtin(icon)||!col||strlen(col)!=7||!DeckMath::parseColor(col,staged[i].color))return false;
    if(strlen(bitmap)!=0&&strlen(bitmap)!=256)return false;
    if(strlen(bitmap)==256){
      for(int j=0;j<128;++j){int hi=DeckMath::hexDigit(bitmap[2*j]),lo=DeckMath::hexDigit(bitmap[2*j+1]);if(hi<0||lo<0)return false;staged[i].bitmap[j]=(hi<<4)|lo;}
      staged[i].custom=true;
    }
    strlcpy(staged[i].label,label,sizeof(staged[i].label));strlcpy(staged[i].icon,icon,sizeof(staged[i].icon));strlcpy(staged[i].colorText,col,sizeof(staged[i].colorText));
  }
  // Apply only after the entire transaction validates.
  memcpy(tiles,staged,sizeof(tiles));strlcpy(profileId,p,sizeof(profileId));strlcpy(profileName,n,sizeof(profileName));strlcpy(uiLang,lang,sizeof(uiLang));brightness=bright;
  pressed=-1;canceled=true;setBrightness();
  if(persist&&storageReady){
    DynamicJsonDocument saved(6144);saved["profile"]=profileId;saved["name"]=profileName;saved["brightness"]=brightness;saved["lang"]=uiLang;
    JsonArray buttons=saved.createNestedArray("buttons");
    for(int i=0;i<6;++i){
      JsonObject b=buttons.createNestedObject();b["label"]=tiles[i].label;b["icon"]=tiles[i].icon;b["color"]=tiles[i].colorText;
      if(tiles[i].custom){char hex[257];for(int j=0;j<128;++j)sprintf(hex+j*2,"%02x",tiles[i].bitmap[j]);b["bitmap"]=hex;}
      else b["bitmap"]="";
    }
    String serialized;serializeJson(saved,serialized);
    if(prefs.getString("layout","")!=serialized&&prefs.putString("layout",serialized)==0)reply("warning",nullptr,"Layout applied but could not be saved to flash.");
  }
  drawDeck();return true;
}
void calibrationScreen(){
  tft.fillScreen(color(BACKGROUND));
  deckText(tft,tr("TOUCH CALIBRATION","معايرة اللمس"),160,8,TFT_WHITE,1);
  char line[48];
  snprintf(line,sizeof(line),uiArabic()?"اضغط الهدف %d / 4":"Press target %d / 4",calIndex+1);
  deckText(tft,line,160,96,color(MUTED),1);
  deckText(tft,tr("Hold briefly, then lift.","اضغط قليلا ثم ارفع"),160,120,color(MUTED),1);
  int x=calTargets[calIndex].x,y=calTargets[calIndex].y;
  tft.drawCircle(x,y,10,color(PINK));tft.drawLine(x-15,y,x+15,y,TFT_WHITE);tft.drawLine(x,y-15,x,y+15,TFT_WHITE);
}
void beginCalibration(){
  calibrated=false;calibrating=true;calIndex=0;calTouch=false;calSamples=0;calX=calY=0;calRetryAt=0;
  pressed=-1;armed=false;calibrationScreen();reply("calibration",nullptr,"started");
}
void handleCalibration(bool down,TS_Point p){
  uint32_t now=millis();
  if(calRetryAt){if(int32_t(now-calRetryAt)>=0)beginCalibration();return;}
  if(down){
    calTouch=true;calLastDown=now;
    if(calSamples<100){calX+=p.x;calY+=p.y;++calSamples;}
  }else if(calTouch&&uint32_t(now-calLastDown)>90){
    calTouch=false;
    if(calSamples<6){calX=calY=calSamples=0;return;}
    calRaw[calIndex]={(float)calX/calSamples,(float)calY/calSamples};calX=calY=calSamples=0;++calIndex;
    if(calIndex<4){calibrationScreen();return;}
    DeckMath::Affine candidate;bool ok=DeckMath::solve(calRaw,calTargets,candidate);
    DeckMath::Point check=DeckMath::transform(candidate,calRaw[3]);
    float dx=check.x-calTargets[3].x,dy=check.y-calTargets[3].y;
    if(!ok||dx*dx+dy*dy>225){
      tft.fillScreen(color(BACKGROUND));
      deckText(tft,tr("Please try again","حاول مرة اخرى"),160,88,TFT_WHITE,1);
      deckText(tft,tr("Press the center of each target.","اضغط وسط كل هدف"),160,116,color(MUTED),1);
      calRetryAt=now+1800;reply("calibration",nullptr,"retry");return;
    }
    transform=candidate;calibrated=true;calibrating=false;
    if(storageReady){
      if(prefs.putBytes("cal",&transform,sizeof(transform))!=sizeof(transform))reply("warning",nullptr,"Calibration could not be saved.");
      else prefs.putUInt("calVersion",CAL_VERSION);
    }
    drawDeck();reply("calibration",nullptr,"complete");
  }
}
void emitPress(int id,const char* trigger){
  if(!online()||!armed||calibrating)return;
  StaticJsonDocument<256> d;d["type"]="press";d["id"]=id;d["trigger"]=trigger;d["profile"]=profileId;d["seq"]=++seq;d["boot"]=bootId;emitDoc(d);
}
void pollTouch(){
  uint32_t now=millis();if(uint32_t(now-lastPoll)<10)return;lastPoll=now;
  bool down=touch.touched();TS_Point p;
  if(down){p=touch.getPoint();down=p.z>350;}
  if(calibrating){handleCalibration(down,p);return;}
  if(down){
    DeckMath::Point mapped=DeckMath::transform(transform,{(float)p.x,(float)p.y});
    int id=DeckMath::hitTest(lroundf(mapped.x),lroundf(mapped.y));
    if(!lastDown){pressed=id;downSince=now;holdSent=false;canceled=false;if(pressed>=0)drawTile(pressed,true);}
    else if(id!=pressed)canceled=true;
    lastDown=now;
    if(pressed>=0&&!canceled&&!holdSent&&uint32_t(now-downSince)>=HOLD_MS){emitPress(pressed,"hold");holdSent=true;}
  }else if(lastDown&&uint32_t(now-lastDown)>70){
    if(pressed>=0){
      if(!canceled&&!holdSent&&uint32_t(lastDown-downSince)>=30)emitPress(pressed,"tap");
      drawTile(pressed);
    }
    pressed=-1;lastDown=0;
  }
}
void handleMessage(){
  inputDoc.clear();auto err=deserializeJson(inputDoc,lineBuffer);
  if(err){reply("error",nullptr,"Invalid or oversized JSON.");return;}
  const char* type=inputDoc["type"]|"";const char* request=inputDoc["request"]|"";
  if(strlen(request)>40){reply("error",nullptr,"Request ID is too long.");return;}
  if(strcmp(type,"hello")==0){
    if(inputDoc["protocol"]!=1){reply("error",nullptr,"Protocol version must be 1.");return;}
    hostSeen=true;lastHost=millis();armed=false;hello();
  }else if(strcmp(type,"ping")==0&&hostSeen){
    if(!inputDoc["armed"].is<bool>()){reply("error",nullptr,"armed must be a boolean.");return;}
    lastHost=millis();armed=inputDoc["armed"].as<bool>()&&!calibrating;
    StaticJsonDocument<128> d;d["type"]="pong";d["armed"]=armed;d["uptime"]=millis()/1000;emitDoc(d);
  }else if(strcmp(type,"config")==0&&hostSeen){
    if(inputDoc["protocol"]!=1||!applyConfig(inputDoc.as<JsonObject>(),true))reply("error",request,"Invalid layout; previous layout preserved.");
    else{lastHost=millis();reply("ack",request,"saved");}
  }else if(strcmp(type,"calibrate")==0&&hostSeen){beginCalibration();reply("ack",request,"calibrating");}
  else if(strcmp(type,"identify")==0&&hostSeen){hello();}
  else reply("error",request,"Unknown command or missing handshake.");
}
void readSerial(){
  int budget=2048;
  while(Serial.available()&&budget--){
    char c=(char)Serial.read();
    if(c=='\n'){
      if(droppingLine){reply("error",nullptr,"Line exceeded 8192 bytes.");droppingLine=false;lineLength=0;continue;}
      lineBuffer[lineLength]='\0';if(lineLength)handleMessage();lineLength=0;
    }else if(c!='\r'&&!droppingLine){
      if(lineLength>=LINE_LIMIT){droppingLine=true;lineLength=0;}else lineBuffer[lineLength++]=c;
    }
  }
}
void setup(){
  Serial.setRxBufferSize(8192);Serial.begin(115200);
  snprintf(bootId,sizeof(bootId),"%08lx%08lx",(unsigned long)esp_random(),(unsigned long)esp_random());
  // CYD RGB LED is active-low. Keep it off; these pins are not used for macros.
  const int ledPins[]={4,16,17};
  for(int pin:ledPins){pinMode(pin,OUTPUT);digitalWrite(pin,HIGH);}
  pinMode(0,INPUT_PULLUP);
  tft.beginWide();
  ledcSetup(0,12000,8);ledcAttachPin(21,0);setBrightness();
  touchBus.begin(TOUCH_CLK,TOUCH_MISO,TOUCH_MOSI,TOUCH_CS);touch.begin(touchBus);touch.setRotation(0);
  const char* labels[]={"Mic toggle","Record","Play / pause","Browser","Screenshot","Next profile"};
  const char* icons[]={"mic","record","play","browser","camera","grid"};
  const char* colors[]={"#7244A3","#EB4167","#916AB0","#55318D","#B85A90","#3C255F"};
  for(int i=0;i<6;++i){strlcpy(tiles[i].label,labels[i],sizeof(tiles[i].label));strlcpy(tiles[i].icon,icons[i],sizeof(tiles[i].icon));strlcpy(tiles[i].colorText,colors[i],sizeof(tiles[i].colorText));DeckMath::parseColor(colors[i],tiles[i].color);}
  storageReady=prefs.begin("alriyanedeck",false);
  if(storageReady){
    String saved=prefs.getString("layout","");
    if(saved.length()&&saved.length()<6144&&!deserializeJson(inputDoc,saved))applyConfig(inputDoc.as<JsonObject>(),false);
    if(prefs.getUInt("calVersion",0)==CAL_VERSION&&prefs.getBytesLength("cal")==sizeof(transform)){
      prefs.getBytes("cal",&transform,sizeof(transform));
      calibrated=std::isfinite(transform.a)&&std::isfinite(transform.b)&&std::isfinite(transform.c)&&std::isfinite(transform.d)&&std::isfinite(transform.e)&&std::isfinite(transform.f)
        &&fabsf(transform.a*transform.e-transform.b*transform.d)>0.00001f;
    }
  }
  if(!calibrated)beginCalibration();else drawDeck();
  hello();
}
void loop(){
  readSerial();pollTouch();uint32_t now=millis();
  if(!online())armed=false;
  if(!calibrating&&(online()!=drawnOnline||armed!=drawnArmed))drawHeader();
  if(digitalRead(0)==LOW){
    if(!bootDown)bootDown=now;
    if(!bootHandled&&uint32_t(now-bootDown)>1800){bootHandled=true;beginCalibration();}
  }else{bootDown=0;bootHandled=false;}
  delay(1);
}
