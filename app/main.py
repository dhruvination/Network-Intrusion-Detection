import base64
import csv
import io
import sqlite3
from contextlib import contextmanager
from collections import Counter
from functools import lru_cache
import joblib
import pandas as pd
from fastapi import FastAPI, Request, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool
from .config import ROOT, MODEL, DB, FEATURES, COLS, MAX_BYTES, MAX_ROWS
from .ml import predict

app=FastAPI(title='NetGuard | Network Intrusion Detection',version='1.0.0')
app.mount('/static',StaticFiles(directory=ROOT/'app/static'),name='static')
templates=Jinja2Templates(directory=ROOT/'app/templates')

@contextmanager
def db():
    DB.parent.mkdir(exist_ok=True)
    con=sqlite3.connect(DB,timeout=10)
    try:
        con.row_factory=sqlite3.Row
        con.execute('CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, mode TEXT, source TEXT, total INTEGER, normal INTEGER, suspected INTEGER)')
        yield con
        con.commit()
    finally: con.close()

@lru_cache(maxsize=1)
def load_bundle(mtime):
    bundle=joblib.load(MODEL)
    if bundle['features']!=COLS: raise ValueError('Model feature schema mismatch. Retrain the model.')
    return bundle

def model_bundle():
    if not MODEL.exists(): raise ValueError('Model not trained. Run python train.py --demo first.')
    return load_bundle(MODEL.stat().st_mtime_ns)

def metrics():
    try: return model_bundle()['metrics']
    except (ValueError,OSError): return None

def history():
    with db() as con:
        totals=dict(con.execute('SELECT COUNT(*) AS runs, COALESCE(SUM(total),0) AS total, COALESCE(SUM(normal),0) AS normal, COALESCE(SUM(suspected),0) AS suspected FROM runs').fetchone())
        recent=[dict(r) for r in con.execute('SELECT * FROM runs ORDER BY id DESC LIMIT 30')]
    return totals,recent

def analyse(frame,mode):
    bundle=model_bundle(); rows=predict(bundle,frame)
    normal=sum(r['status']=='Normal' for r in rows)
    source='Demo' if bundle['metrics']['demo'] else 'User-trained'
    with db() as con:
        con.execute('INSERT INTO runs(mode,source,total,normal,suspected) VALUES (?,?,?,?,?)',(mode,source,len(rows),normal,len(rows)-normal))
    return rows,source

def render(request,page,**kwargs):
    return templates.TemplateResponse(request=request,name=page,context={'metrics':metrics(),**kwargs})

def result_page(request,rows,source):
    output=io.StringIO(); writer=csv.DictWriter(output,fieldnames=['row','label','status','confidence']); writer.writeheader()
    # Neutralize spreadsheet formula prefixes for labels from user-supplied training files.
    for row in rows:
        safe=row.copy()
        if safe['label'].startswith(('=','+','-','@','\t','\r')): safe['label']="'"+safe['label']
        writer.writerow(safe)
    encoded=base64.b64encode(output.getvalue().encode()).decode()
    return render(request,'results.html',rows=rows[:100],total=len(rows),counts=Counter(r['label'] for r in rows),normal=sum(r['status']=='Normal' for r in rows),source=source,download=encoded)

@app.get('/',response_class=HTMLResponse)
def home(request:Request):
    totals,recent=history(); return render(request,'index.html',totals=totals,recent=recent[:6])

@app.get('/predict',response_class=HTMLResponse)
def predict_form(request:Request): return render(request,'predict.html',features=FEATURES)

@app.post('/predict',response_class=HTMLResponse)
async def predict_submit(request:Request):
    form=await request.form(); values={c:form.get(c,'') for c in COLS}
    try:
        rows,source=await run_in_threadpool(analyse,pd.DataFrame([values]),'Manual')
        return result_page(request,rows,source)
    except ValueError as e: return render(request,'predict.html',features=FEATURES,values=values,error=str(e))

@app.get('/batch',response_class=HTMLResponse)
def batch_form(request:Request): return render(request,'batch.html',max_rows=MAX_ROWS)

@app.post('/batch',response_class=HTMLResponse)
async def batch_submit(request:Request,file:UploadFile=File(...)):
    try:
        if not (file.filename or '').lower().endswith('.csv'): raise ValueError('Upload a CSV file.')
        raw=await file.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES: raise ValueError('File exceeds 8 MB.')
        frame=pd.read_csv(io.BytesIO(raw),nrows=MAX_ROWS+1,encoding='utf-8-sig')
        if len(frame)>MAX_ROWS: raise ValueError(f'Maximum {MAX_ROWS} rows per upload.')
        rows,source=await run_in_threadpool(analyse,frame,'CSV')
        return result_page(request,rows,source)
    except (ValueError,UnicodeError,pd.errors.ParserError) as e: return render(request,'batch.html',max_rows=MAX_ROWS,error=str(e))
    finally: await file.close()

@app.get('/model',response_class=HTMLResponse)
def model_page(request:Request): return render(request,'model.html')

@app.get('/history',response_class=HTMLResponse)
def history_page(request:Request):
    totals,recent=history(); return render(request,'history.html',totals=totals,recent=recent)

@app.get('/sample.csv')
def sample(): return FileResponse(ROOT/'data/sample_traffic.csv',filename='sample_traffic.csv',media_type='text/csv')

@app.get('/api/health')
def health(): return {'model_ready':metrics() is not None,'source':(metrics() or {}).get('source')}

@app.post('/api/predict')
def api_predict(features:dict[str,float]):
    try:
        rows,source=analyse(pd.DataFrame([features]),'API'); return {'source':source,'prediction':rows[0]}
    except ValueError as e: raise HTTPException(422,str(e)) from e
