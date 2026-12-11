"""Train using generated demonstration flows or labelled CICIDS2017 CSV files."""
import argparse
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from app.config import COLS, MODEL, ROOT
from app.ml import clean_features


def demo_data(n=6000):
    rng = np.random.default_rng(42)
    # Fictional distributions with deliberate overlap; not captured network traffic.
    profiles = {'BENIGN': (12, 10, 420, 600, 120000, 1, 1),
                'DDoS': (70, 5, 130, 100, 55000, 1, 0),
                'PortScan': (3, 2, 65, 60, 16000, 1, 0),
                'DoS': (45, 9, 180, 180, 70000, 1, 1),
                'Brute Force': (14, 8, 100, 120, 80000, 1, 1)}
    labels = rng.choice(list(profiles), n, p=[.5,.16,.12,.12,.1])
    rows=[]
    for label in labels:
        f,b,fs,bs,d,s,a=profiles[label]
        f=max(1,int(rng.lognormal(np.log(f),.65))); b=max(0,int(rng.lognormal(np.log(b),.65)))
        fb=int(f*rng.lognormal(np.log(fs),.55)); bb=int(b*rng.lognormal(np.log(bs),.55))
        d=max(1,int(rng.lognormal(np.log(d),.95)))
        rows.append([d,f,b,fb,bb,(fb+bb)*1e6/d,(f+b)*1e6/d,(fb+bb)/(f+b),int(rng.random()<(.85 if s else .1)),int(rng.random()<(.8 if a else .2)),label])
    return pd.DataFrame(rows,columns=COLS+['Label'])


def load_real(path, cap):
    paths = sorted(path.rglob('*.csv')) if path.is_dir() else [path]
    if not paths: raise ValueError('No CSV files found.')
    parts=[]
    for p in paths:
        chunks=[]
        # Keep a random sample from each chunk, then from the file to bound RAM.
        for df in pd.read_csv(p, chunksize=50000, encoding='utf-8-sig', encoding_errors='replace',
                              usecols=lambda c: c.strip() in COLS+['Label'], low_memory=False):
            df.columns=df.columns.str.strip()
            if 'Label' not in df: raise ValueError(f'Missing Label in {p.name}')
            if cap:
                df=df.sample(min(len(df), max(1, int(cap*len(df)/50000))), random_state=42)
            chunks.append(df)
        if not chunks: continue
        frame=pd.concat(chunks,ignore_index=True)
        if cap and len(frame)>cap: frame=frame.sample(cap,random_state=42)
        parts.append(frame)
        print(f'{p.name}: {len(frame):,} sampled rows')
    if not parts: raise ValueError('No usable input files.')
    return pd.concat(parts,ignore_index=True)


def train(args):
    raw=demo_data() if args.demo else load_real(args.data,args.max_per_file)
    x=clean_features(raw)
    labels=raw['Label'].astype('string').str.strip()
    good=x.notna().all(axis=1)&(x>=0).all(axis=1)&labels.notna()&(labels!='')
    frame=x.loc[good].copy(); frame['Label']=labels.loc[good].astype(str)
    before=len(frame); frame=frame.drop_duplicates()
    # Remove ambiguous identical feature vectors with conflicting labels to avoid leakage across splits.
    conflicts=frame.duplicated(subset=COLS,keep=False)
    frame=frame.loc[~conflicts]
    counts=frame.Label.value_counts(); rare=counts[counts<5].index.tolist()
    frame=frame.loc[~frame.Label.isin(rare)]
    if frame.Label.nunique()<2 or 'BENIGN' not in set(frame.Label):
        raise ValueError('Need BENIGN and at least one attack class, each with >=5 usable rows.')
    x_train,x_test,y_train,y_test=train_test_split(frame[COLS],frame.Label,test_size=.25,random_state=42,stratify=frame.Label)
    clf=RandomForestClassifier(n_estimators=100, max_depth=20, min_samples_leaf=2, class_weight='balanced_subsample', random_state=42,n_jobs=-1)
    clf.fit(x_train,y_train); pred=clf.predict(x_test)
    precision,recall,f1,_=precision_recall_fscore_support(y_test,pred,average='macro',zero_division=0)
    classes=clf.classes_.tolist()
    metrics={'source':'Synthetic demo (not real traffic)' if args.demo else 'CICIDS2017-format CSV supplied by user',
             'demo':args.demo,'accuracy':float(accuracy_score(y_test,pred)), 'precision':float(precision),'recall':float(recall),'f1':float(f1),
             'train_rows':len(x_train),'test_rows':len(x_test),'input_rows':len(raw),'invalid_rows':len(raw)-before,'excluded_rare_classes':rare,
             'removed_duplicate_or_conflicting_rows':before-len(frame)-sum(int(counts[c]) for c in rare),
             'classes':classes,'confusion_matrix':confusion_matrix(y_test,pred,labels=classes).tolist(),
             'report':classification_report(y_test,pred,labels=classes,output_dict=True,zero_division=0),
             'feature_importance':sorted(zip(COLS,map(float,clf.feature_importances_)),key=lambda p:-p[1])}
    MODEL.parent.mkdir(exist_ok=True)
    # Replace only after successfully training; load trusted local artifacts only.
    temp=MODEL.with_suffix('.tmp'); joblib.dump({'model':clf,'metrics':metrics,'features':COLS},temp); temp.replace(MODEL)
    (MODEL.parent/'metrics.json').write_text(json.dumps(metrics,indent=2),encoding='utf8')
    if args.demo:
        # Use held-out examples for application demonstration, remove true labels.
        x_test.head(40).to_csv(ROOT/'data'/'sample_traffic.csv',index=False)
    print(json.dumps({k:metrics[k] for k in ['source','accuracy','precision','recall','f1','train_rows','test_rows','excluded_rare_classes']},indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--demo',action='store_true'); mode.add_argument('--data',type=Path)
    parser.add_argument('--max-per-file',type=int,default=40000,help='Random sample cap per input CSV; 0 uses all rows (high RAM).')
    args=parser.parse_args()
    if args.max_per_file<0: parser.error('--max-per-file must be nonnegative')
    train(args)
