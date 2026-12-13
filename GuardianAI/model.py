"""GuardianAI: synthetic event classifier with non-negotiable safety checks."""
from pathlib import Path
import json
import joblib
import pandas as pd
import sklearn
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score

ROOT = Path(__file__).resolve().parent
FEATURES = ['exit_requested','exit_observed','pickup_verified','staff_release_confirmed','help_requested','camera_available']
LABELS = ['normal','verify','urgent_review']
DATA = ROOT / 'data/events.csv'
MODEL = ROOT / 'models/guardianai.joblib'
REPORT = ROOT / 'models/evaluation.json'

def validate(event):
    if not isinstance(event, dict) or set(event) != set(FEATURES):
        raise ValueError('Provide exactly the six event fields.')
    for key in FEATURES:
        allowed = (-1,0,1) if key == 'pickup_verified' else (0,1)
        if type(event[key]) is not int or event[key] not in allowed:
            raise ValueError(f'Invalid value for {key}.')
    return event

def safety_rule(e):
    if e['help_requested']:
        return 'urgent_review', 'Explicit SOS request received.'
    if e['exit_observed'] and (e['pickup_verified']==0 or not e['staff_release_confirmed']):
        return 'urgent_review', 'Observed exit without completed authorization or staff release.'
    if not e['camera_available']:
        return 'verify', 'Camera unavailable; staff must check manually.'
    if e['exit_observed'] and e['pickup_verified']==-1:
        return 'verify', 'Pickup authorization is unknown.'
    if e['exit_requested'] and (e['pickup_verified']!=1 or not e['staff_release_confirmed']):
        return 'verify', 'Requested release needs verification.'
    return 'normal', 'No configured alert condition detected.'

def train():
    df = pd.read_csv(DATA)
    X, y = df[FEATURES], df['recommended_action']
    X_train,X_test,y_train,y_test = train_test_split(X,y,test_size=.25,random_state=42,stratify=y)
    estimator = DecisionTreeClassifier(random_state=42).fit(X_train,y_train)
    pred = estimator.predict(X_test)
    report = {'source':'Synthetic rule-labelled combinations, NOT real kidnapping data',
              'rows':len(df),'train_rows':len(X_train),'test_rows':len(X_test),
              'accuracy':accuracy_score(y_test,pred),
              'labels':LABELS,'confusion_matrix':confusion_matrix(y_test,pred,labels=LABELS).tolist(),
              'classification_report':classification_report(y_test,pred,labels=LABELS,output_dict=True,zero_division=0),
              'sklearn_version':sklearn.__version__}
    final_model = DecisionTreeClassifier(random_state=42).fit(X,y)
    MODEL.parent.mkdir(exist_ok=True)
    joblib.dump(final_model,MODEL)
    REPORT.write_text(json.dumps(report,indent=2),encoding='utf-8')
    return final_model, report

def predict(model,event):
    e=validate(event)
    frame=pd.DataFrame([[e[k] for k in FEATURES]],columns=FEATURES)
    raw=str(model.predict(frame)[0])
    required, reason=safety_rule(e)
    # Never let ML suppress a configured safety alert.
    result=LABELS[max(LABELS.index(raw),LABELS.index(required))]
    if LABELS.index(raw)>LABELS.index(required):
        reason='Model suggests a higher review level; staff must verify.'
    return {'decision':result,'model_prediction':raw,'safety_override':result!=raw,'reason':reason}

if __name__=='__main__':
    _, report=train()
    print(json.dumps(report,indent=2))
