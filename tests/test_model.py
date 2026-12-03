import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'desktop'))
from deck.model import *

class ModelTests(unittest.TestCase):
    def setUp(self):self.config=default_config()
    def test_default_has_six_keys(self):
        self.assertTrue(all(len(p['buttons'])==6 for p in self.config['profiles']))
    def test_validation_does_not_mutate_input(self):
        before=copy.deepcopy(self.config);validate_config(self.config);self.assertEqual(before,self.config)
    def test_missing_schema_rejected(self):
        self.config.pop('schema')
        with self.assertRaises(ValidationError):validate_config(self.config)
    def test_wrong_button_count_rejected(self):
        self.config['profiles'][0]['buttons'].pop()
        with self.assertRaises(ValidationError):validate_config(self.config)
    def test_duplicate_profile_ids_rejected(self):
        self.config['profiles'][1]['id']='creator'
        with self.assertRaises(ValidationError):validate_config(self.config)
    def test_color_rejected(self):
        self.config['profiles'][0]['buttons'][0]['color']='red'
        with self.assertRaises(ValidationError):validate_config(self.config)
    def test_label_length_and_unicode_rejected(self):
        for text in ['1234567890123','line\nbreak','','🌸','مرحبا مرحبا مرحبا']:
            with self.subTest(text=text):
                config=default_config();config['profiles'][0]['buttons'][0]['label']=text
                with self.assertRaises(ValidationError):validate_config(config)
    def test_bitmap_exact_size(self):
        b=self.config['profiles'][0]['buttons'][0];b['bitmap']='ff'*128
        self.assertEqual(validate_config(self.config)['profiles'][0]['buttons'][0]['bitmap'],b['bitmap'])
        b['bitmap']='ff'*127
        with self.assertRaises(ValidationError):validate_config(self.config)
    def test_hotkey_aliases(self):self.assertEqual(parse_hotkey('Control + Shift + M'),['ctrl','shift','m'])
    def test_bad_hotkeys_rejected(self):
        for value in ['ctrl+ctrl+a','a+ctrl','ctrl','ctrl+unknown','ctrl+a+b','ctrl++','']:
            with self.subTest(value=value),self.assertRaises(ValidationError):parse_hotkey(value)
    def test_named_plus_supported(self):self.assertEqual(parse_hotkey('ctrl+plus'),['ctrl','plus'])
    def test_url_schemes_restricted(self):
        for url in ['file:///etc/passwd','javascript:alert(1)','ftp://site.test','https://user:pass@example.com','https://example.com/ a','https://[bad']:
            with self.subTest(url=url),self.assertRaises(ValidationError):validate_action({'type':'url','value':url},{'creator'})
    def test_valid_url(self):self.assertEqual(validate_action({'type':'url','value':'https://example.com/path?q=1'},{'creator'})['value'],'https://example.com/path?q=1')
    def test_app_requires_absolute_exe(self):
        for path in ['cmd','powershell.ps1','relative.exe',r'C:\scripts\run.cmd']:
            with self.subTest(path=path),self.assertRaises(ValidationError):validate_action({'type':'app','value':path},{'creator'})
    def test_exe_argv_preserved(self):
        action=validate_action({'type':'app','value':r'C:\Program Files\Tool\tool.exe','args':['--profile','One two']},{'creator'})
        self.assertEqual(action['args'],['--profile','One two'])
    def test_delay_limits(self):
        for value in [True,-1,10001,1.5,'200']:
            with self.subTest(value=value),self.assertRaises(ValidationError):validate_action({'type':'delay','ms':value},{'creator'})
    def test_sequence_total_delay_limit(self):
        self.config['profiles'][0]['buttons'][0]['tap']=[{'type':'delay','ms':10000}]*4
        with self.assertRaises(ValidationError):validate_config(self.config)
    def test_profile_switch_last_only(self):
        self.config['profiles'][0]['buttons'][0]['tap']=[{'type':'profile','value':'focus'},{'type':'delay','ms':1}]
        with self.assertRaises(ValidationError):validate_config(self.config)
    def test_unknown_profile_target_rejected(self):
        with self.assertRaises(ValidationError):validate_action({'type':'profile','value':'not-there'},{'creator'})
    def test_arabic_label_and_language(self):
        config=default_config();config['profiles'][0]['name']='استوديو';config['profiles'][0]['buttons'][0]['label']='ميكروفون'
        clean=validate_config(config)
        self.assertEqual(clean['profiles'][0]['buttons'][0]['label'],'ميكروفون')
        self.assertEqual(device_config(clean,'9','ar')['lang'],'ar')
        self.assertEqual(device_config(clean,'9')['lang'],'en')
    def test_no_actions_sent_to_device(self):
        packet=device_config(self.config,'12');text=json.dumps(packet)
        for private in ['hotkey','https://','ctrl+','tap','hold','args']:self.assertNotIn(private,text)
        self.assertEqual(packet['request'],'12');self.assertEqual(len(packet['buttons']),6)
    def test_atomic_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'nested/config.json';write_config(p,self.config)
            self.assertEqual(read_config(p),self.config);self.assertFalse(list(p.parent.glob('*.tmp')))
    def test_invalid_save_preserves_previous(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'config.json';write_config(p,self.config);before=p.read_bytes()
            self.config['brightness']=0
            with self.assertRaises(ValidationError):write_config(p,self.config)
            self.assertEqual(before,p.read_bytes())
    def test_oversize_file_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'large.json';p.write_text(' '*1_000_001)
            with self.assertRaises(ValidationError):read_config(p)
    def test_duplicate_is_independent(self):
        new=duplicate_profile(self.config,'creator');self.assertEqual(len(new['profiles']),3)
        self.assertNotEqual(new['active_profile'],'creator');new['profiles'][-1]['buttons'][0]['label']='Different'
        self.assertEqual(self.config['profiles'][0]['buttons'][0]['label'],'Mic toggle')
    def test_extra_keys_removed(self):
        self.config['unexpected']='not-retained'
        self.assertNotIn('unexpected',validate_config(self.config))
    def test_typed_unicode_allowed(self):
        a=validate_action({'type':'text','value':'Hello مرحبا 🌸'},{'creator'});self.assertIn('مرحبا',a['value'])
    def test_brightness_boolean_rejected(self):
        self.config['brightness']=True
        with self.assertRaises(ValidationError):validate_config(self.config)
    def test_unknown_icon_rejected(self):
        self.config['profiles'][0]['buttons'][0]['icon']='missing'
        with self.assertRaises(ValidationError):validate_config(self.config)
    def test_schema_boolean_rejected(self):
        self.config['schema']=True
        with self.assertRaises(ValidationError):validate_config(self.config)
    def test_malformed_profile_target_rejected(self):
        with self.assertRaises(ValidationError):validate_action({'type':'profile','value':[]},{'creator'})
    def test_deep_json_rejected_cleanly(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'deep.json';p.write_text('['*2000+'0'+']'*2000)
            with self.assertRaises(ValidationError):read_config(p)
    def test_oversized_save_preserves_previous(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'profiles.json';write_config(p,self.config);before=p.read_bytes()
            config=default_config()
            for i in range(6):
                profile=copy.deepcopy(config['profiles'][0]);profile['id']='large'+str(i)
                for button in profile['buttons']:
                    button['tap']=[{'type':'text','value':'x'*2000} for _ in range(12)]
                    button['hold']=copy.deepcopy(button['tap'])
                config['profiles'].append(profile)
            with self.assertRaises(ValidationError):write_config(p,config)
            self.assertEqual(before,p.read_bytes())
    def test_version_consistency(self):
        root=Path(__file__).resolve().parents[1]
        self.assertEqual((root/'VERSION').read_text().strip(),VERSION)
        self.assertIn('VERSION[]="'+VERSION+'"',(root/'firmware/src/main.cpp').read_text())
if __name__=='__main__':unittest.main()
