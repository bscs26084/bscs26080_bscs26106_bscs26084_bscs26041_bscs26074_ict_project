import unittest
import pandas as pd
import model

class SafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.estimator,cls.report=model.train()
    def test_every_synthetic_combination(self):
        df=pd.read_csv(model.DATA)
        for _,row in df.iterrows():
            event={k:int(row[k]) for k in model.FEATURES}
            with self.subTest(event=row.event_id):
                self.assertEqual(model.predict(self.estimator,event)['decision'],row.recommended_action)
    def test_emergency_overrides_incorrect_model(self):
        class WrongModel:
            def predict(self,frame): return ['normal']
        event=dict(zip(model.FEATURES,[1,0,1,1,1,1]))
        result=model.predict(WrongModel(),event)
        self.assertEqual(result['decision'],'urgent_review')
        self.assertTrue(result['safety_override'])
    def test_unknown_verification(self):
        event=dict(zip(model.FEATURES,[1,0,-1,0,0,1]))
        self.assertEqual(model.predict(self.estimator,event)['decision'],'verify')
    def test_bad_input(self):
        with self.assertRaises(ValueError): model.predict(self.estimator,{'help_requested':1})
if __name__=='__main__': unittest.main(verbosity=2)
