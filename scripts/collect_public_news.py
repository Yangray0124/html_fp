"""E7.3 free news acquisition, versioned snapshots and strict as-of features.
No model training. RSS/list supplied headlines/summaries only; no article-fulltext crawl.
"""
import argparse,hashlib,html,json,re,sqlite3,urllib.request,urllib.parse,urllib.error
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from datetime import datetime,timezone,timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];STORE=ROOT/'data/live/E7.3'
FEEDS={k:'https://feeds.feedburner.com/rsscna/'+k for k in ['finance','technology','intworld']}
LISTINGS={'securities':'https://www.cna.com.tw/list/asc.aspx','tsmc_tag':'https://www.cna.com.tw/tag/21764/'}
TOPICS={'earnings':['營收','財報','獲利','EPS','每股盈餘'],'outlook':['法說','展望','預估','預期'],
 'orders':['訂單','接單','供貨'],'investment':['資本支出','投資','擴廠','建廠'],'dividend':['股利','配息','除息'],
 'policy':['關稅','出口管制','制裁','央行','聯準會','利率'],'incident':['停工','停產','火災','地震','資安'],
 'clarification':['澄清','否認','不實'],'market_recap':['收盤','終場','盤中','開高走低','開低走高']}
SECTOR_TERMS={'semiconductor':['半導體','晶圓','CoWoS','先進封裝','輝達','NVIDIA'],
 'electronics':['伺服器','AI','人工智慧','散熱','電子零組件'], 'finance':['金控','銀行','保險'],
 'shipping':['海運','貨櫃','運價'],'materials':['石化','塑化','鋼鐵','油價'], 'telecom':['電信','5G'],
 'consumer':['食品','零售','汽車','遊戲']}

def utc(dt):return dt.astimezone(timezone.utc).isoformat(timespec='seconds')
def digest(s):return hashlib.sha256(s.encode() if isinstance(s,str) else s).hexdigest()
def clean(s):return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',s or ''))).strip()
def canonical(url):
    p=urllib.parse.urlsplit(url);return urllib.parse.urlunsplit((p.scheme.lower(),p.netloc.lower(),p.path,'',''))

def stock_catalog():
    names={}
    for line in (ROOT/'docs/TOP50_COMPANIES_TAIEX.md').read_text().splitlines():
        m=re.match(r'\|\s*\d+\s*\|\s*(\d{4})\s*\|\s*([^|]+)',line)
        if m:names[m[1]]=m[2].strip()
    assert len(names)==50
    aliases={sid:[name] for sid,name in names.items()}
    additions={'2330':['TSMC','台積公司'],'2317':['Foxconn','Hon Hai'],'2454':['MediaTek'],'2308':['Delta Electronics'],
     '2382':['Quanta'],'2412':['中華電信'],'3711':['日月光','ASE Technology'],'2303':['UMC'],'6669':['Wiwynn'],
     '5871':['中租'],'2357':['ASUS'],'3045':['台灣大哥大'],'3231':['Wistron'],'4904':['遠傳電信'],
     '2883':['凱基金控','開發金'],'2301':['光寶'],'2395':['Advantech'],'3034':['Novatek'],'2379':['Realtek'],
     '8069':['E Ink'],'2887':['台新金'],'3661':['世芯'],'2603':['長榮海運'],'2609':['陽明海運']}
    for sid,words in additions.items():aliases[sid]+=words
    aliases['1216']=['統一企業'] # Bare 統一 is an ordinary word and not reliably an entity.
    return names,aliases

def classify(title,summary,aliases):
    text=clean(title+' '+summary).replace('臺','台');candidates=[]
    blocked=[]
    for bad in ['元太外匯','東南亞','南亞地區','南亞國家','南亞次大陸','台灣大學','台灣大哥大基金會','南亞科','南亞科技','長榮航','長榮航空','長榮大學','陽明交通大學','陽明交大','陽明山','台塑集團']:
        blocked.extend((m.start(),m.end()) for m in re.finditer(re.escape(bad),text))
    for sid,words in aliases.items():
        for word in words:
            normalized=word.replace('臺','台');pattern=re.escape(normalized)
            if re.search('[a-zA-Z]',normalized):pattern=r'(?<![A-Za-z0-9])'+pattern+r'(?![A-Za-z0-9])'
            for match in re.finditer(pattern,text,re.I):
                if any(match.start()<end and match.end()>start for start,end in blocked):continue
                candidates.append((match.start(),match.end(),sid,word))
        for match in re.finditer(r'(?:股票代號\s*[:：]?\s*|[（(])'+sid+r'(?:[）)]|\b)',text):candidates.append((match.start(),match.end(),sid,sid))
    accepted=[]
    for item in sorted(candidates,key=lambda v:-(v[1]-v[0])):
        if not any(item[0]<old[1] and item[1]>old[0] for old in accepted):accepted.append(item)
    stocks=sorted({x[2] for x in accepted})
    topics=[k for k,words in TOPICS.items() if any(word.lower() in text.lower() for word in words)]
    sectors=[k for k,words in SECTOR_TERMS.items() if any((re.search(r'\b'+re.escape(word)+r'\b',text,re.I) if word.isascii() else word in text) for word in words)]
    return stocks,topics,sectors

def init_db(path):
    con=sqlite3.connect(path)
    con.executescript('''CREATE TABLE IF NOT EXISTS fetches(fetch_id TEXT PRIMARY KEY,source TEXT,url TEXT,fetched_utc TEXT,status INTEGER,sha256 TEXT,raw_path TEXT,error TEXT,retry_after TEXT);
    CREATE TABLE IF NOT EXISTS versions(version_id TEXT PRIMARY KEY,article_id TEXT,url TEXT,title TEXT,summary TEXT,published_utc TEXT,provider_seen_utc TEXT,first_seen_utc TEXT,last_seen_utc TEXT,source_kind TEXT,source_name TEXT);
    CREATE TABLE IF NOT EXISTS observations(fetch_id TEXT,version_id TEXT,PRIMARY KEY(fetch_id,version_id));''');return con

def insert(con,record,fetch_id,seen):
    url=canonical(record['url']);article_id=digest(url)
    # GDELT index time is not misrepresented as original publication time.
    payload={k:record.get(k) for k in ['title','summary','published_utc','provider_seen_utc','source_kind']}
    version_id=digest(url+'\n'+json.dumps(payload,ensure_ascii=False,sort_keys=True))
    con.execute('INSERT INTO versions VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(version_id) DO UPDATE SET last_seen_utc=MAX(last_seen_utc,excluded.last_seen_utc)',
        (version_id,article_id,url,record['title'],record.get('summary',''),record.get('published_utc'),record.get('provider_seen_utc'),seen,seen,record['source_kind'],record['source_name']))
    con.execute('INSERT OR IGNORE INTO observations VALUES(?,?)',(fetch_id,version_id));con.commit()

def fetch(con,source,url):
    started=utc(datetime.now(timezone.utc));status=0;error=None;retry=None;body=b''
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (academic research; RSS metadata collector)'})
        with urllib.request.urlopen(req,timeout=30) as r:body=r.read();status=r.status
    except urllib.error.HTTPError as e:
        status=e.code;retry=e.headers.get('Retry-After');error=str(e);body=e.read()
    except Exception as e:error=str(e)
    seen=utc(datetime.now(timezone.utc));fetch_id=digest(source+'|'+started+'|'+seen+'|'+digest(body))
    raw=STORE/'raw'/f'{source}_{seen.replace(":","")}_{digest(body)[:12]}.bin';raw.parent.mkdir(parents=True,exist_ok=True);raw.write_bytes(body)
    con.execute('INSERT OR IGNORE INTO fetches VALUES(?,?,?,?,?,?,?,?,?)',(fetch_id,source,url,seen,status,digest(body),str(raw.relative_to(ROOT)),error,retry));con.commit()
    return dict(fetch_id=fetch_id,source=source,url=url,seen=seen,status=status,error=error,retry_after=retry,body=body)

def rss_records(body,source):
    root=ET.fromstring(body);records=[]
    for item in root.findall('.//item'):
        title=clean(item.findtext('title'));url=item.findtext('link');date=item.findtext('pubDate')
        if not title or not url:continue
        try:
            dt=parsedate_to_datetime(date);published=utc(dt) if dt.tzinfo else None
        except Exception:published=None
        records.append(dict(title=title,url=url,summary=clean(item.findtext('description')),published_utc=published,provider_seen_utc=None,source_kind='rss',source_name='中央通訊社 / '+source))
    return records

class NewsListParser(HTMLParser):
    def __init__(self):
        super().__init__();self.active=False;self.finished=False;self.depth=0;self.item=None;self.capture=None;self.records=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='ul':
            if not self.active and not self.finished and 'mainList' in a.get('class','').split():self.active=True;self.depth=1;return
            if self.active:self.depth+=1
        if not self.active:return
        if tag=='li':self.item={'title':'','summary':'','url':None,'published_utc':None}
        if self.item is None:return
        if tag=='a' and '/news/' in a.get('href','') and self.item['url'] is None:self.item['url']=urllib.parse.urljoin('https://www.cna.com.tw',a['href'])
        if tag=='h2':self.capture='title'
        if tag=='p' and 'listLead' in a.get('class','').split():self.capture='summary'
        if tag=='time' and a.get('datetime'):
            dt=datetime.fromisoformat(a['datetime']);self.item['published_utc']=utc(dt) if dt.tzinfo else None
    def handle_endtag(self,tag):
        if not self.active:return
        if tag in ['h2','p']:self.capture=None
        if tag=='li' and self.item is not None:
            if self.item['url'] and self.item['title']:
                self.item['title']=clean(self.item['title']);self.item['summary']=clean(self.item['summary']);self.records.append(self.item)
            self.item=None
        if tag=='ul':
            self.depth-=1
            if self.depth==0:self.active=False;self.finished=True
    def handle_data(self,data):
        if self.active and self.item is not None and self.capture:self.item[self.capture]+=data

def listing_records(body,source):
    parser=NewsListParser();parser.feed(body.decode('utf-8-sig'));assert parser.records,'Official list markup not found'
    return [dict(r,provider_seen_utc=None,source_kind='listing',source_name='中央通訊社 / '+source) for r in parser.records]

def asof(con,cutoff):
    # Only versions actually seen before cutoff; no backdating from claimed pubDate.
    rows=pd.read_sql_query('SELECT * FROM versions WHERE first_seen_utc<=? AND published_utc IS NOT NULL AND published_utc<=? ORDER BY first_seen_utc,version_id',con,params=(utc(datetime.fromisoformat(cutoff)-timedelta(seconds=1)),cutoff))
    rows=rows.drop_duplicates('article_id',keep='last')
    if len(rows):
        rows['title_key']=rows.title.map(lambda t:re.sub(r'\W+','',t).lower())
        rows=rows.drop_duplicates(['title_key','published_utc'],keep='first')
    return rows

def make_features(con,cutoff,names,aliases):
    rows=asof(con,cutoff);now=pd.Timestamp(cutoff);result=[]
    for sid,name in names.items():
        record={'id':sid,'name':name,'cutoff_utc':cutoff,'news_count_24h':0,'news_count_72h':0}
        record.update({f'{topic}_count_72h':0 for topic in TOPICS})
        for article in rows.itertuples():
            age=(now-pd.Timestamp(article.published_utc)).total_seconds()/3600
            if not 0<=age<=72:continue
            stocks,topics,_=classify(article.title,article.summary,aliases)
            if sid not in stocks:continue
            record['news_count_72h']+=1;record['news_count_24h']+=int(age<=24)
            for topic in topics:record[f'{topic}_count_72h']+=1
        result.append(record)
    return pd.DataFrame(result)

def checks(names,aliases):
    for text,expected in [('台塑化公布營收',['6505']),('統一超公布財報',['2912']),('南亞科與長榮航公布財報',[]),('東南亞與南亞地區的晶片市場',[]),('台北及元太外匯市場成交',[]),('台灣大學與陽明交大合作',[]),('台積電與TSMC公布財報',['2330'])]:
        assert classify(text,'',aliases)[0]==expected,(text,classify(text,'',aliases))
    c=init_db(':memory:');r=dict(url='https://example.com/a',title='台積電營收',summary='old',published_utc='2026-11-12T00:00:00+00:00',provider_seen_utc=None,source_kind='rss',source_name='test')
    insert(c,r,'one','2026-11-12T01:00:00+00:00');insert(c,r,'repeat','2026-11-14T00:00:00+00:00')
    changed=dict(r,summary='future revision');insert(c,changed,'two','2026-11-14T00:00:00+00:00')
    old=asof(c,'2026-11-13T00:55:00+00:00');assert len(old)==1 and old.iloc[0].summary=='old' and old.iloc[0].first_seen_utc=='2026-11-12T01:00:00+00:00'
    assert asof(c,'2026-11-12T00:55:00+00:00').empty
    assert len(asof(c,'2026-11-14T00:01:00+00:00'))==1;c.close()
    return dict(alias_collision_tests=True,first_seen_preserved=True,revision_asof_cutoff=True,late_collection_not_backdated=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--gdelt-probe',action='store_true');args=ap.parse_args();STORE.mkdir(parents=True,exist_ok=True)
    names,aliases=stock_catalog();tests=checks(names,aliases);con=init_db(STORE/'news.sqlite3');statuses=[]
    for source,url in FEEDS.items():
        result=fetch(con,'cna_'+source,url);records=[]
        if result['status']==200:
            records=rss_records(result['body'],source)
            for r in records:insert(con,r,result['fetch_id'],result['seen'])
        statuses.append({k:v for k,v in result.items() if k!='body'}|{'records':len(records)})
    for source,url in LISTINGS.items():
        result=fetch(con,'cna_'+source,url);records=[]
        if result['status']==200:
            records=listing_records(result['body'],source)
            for r in records:insert(con,r,result['fetch_id'],result['seen'])
        statuses.append({k:v for k,v in result.items() if k!='body'}|{'records':len(records)})
    if args.gdelt_probe:
        params=dict(query='domain:cna.com.tw',mode='ArtList',format='json',maxrecords=250,startdatetime='20260901000000',enddatetime='20260901235959',sort='DateAsc')
        result=fetch(con,'gdelt_sep01','https://api.gdeltproject.org/api/v2/doc/doc?'+urllib.parse.urlencode(params));records=[];parse_error=None
        if result['status']==200:
            try:
                obj=json.loads(result['body'])
                for item in obj.get('articles',[]):
                    seen=item.get('seendate');provider=utc(datetime.strptime(seen,'%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)) if seen else None
                    records.append(dict(url=item['url'],title=clean(item['title']),summary='',published_utc=None,provider_seen_utc=provider,source_kind='historical_search',source_name='GDELT index'))
                for r in records:insert(con,r,result['fetch_id'],result['seen'])
            except Exception as e:parse_error=str(e)
        statuses.append({k:v for k,v in result.items() if k!='body'}|{'records':len(records),'parse_error':parse_error,'result_cap':250,'complete_archive':False})
    rows=pd.read_sql_query('SELECT * FROM versions ORDER BY first_seen_utc,version_id',con)
    # Export content only locally; Git gets aggregate counts and source metadata.
    for key in ['stock_ids','event_types','sector_topics']:rows[key]=''
    for i,row in rows.iterrows():
        stocks,topics,sectors=classify(row.title,row.summary,aliases)
        rows.loc[i,['stock_ids','event_types','sector_topics']]=['|'.join(stocks),'|'.join(topics),'|'.join(sectors)]
    rows.to_csv(STORE/'articles_versions.csv',index=False)
    latest=rows.drop_duplicates('article_id',keep='last');matched=latest[latest.stock_ids.ne('')];matched.to_csv(STORE/'stock_related_news.csv',index=False)
    now=utc(datetime.now(timezone.utc));features=make_features(con,now,names,aliases);features.to_csv(STORE/'features_at_collection.csv',index=False)
    cutoff='2026-11-13T00:55:00+00:00';old_features=make_features(con,cutoff,names,aliases);old_features.to_csv(STORE/'nov13_strict_asof_features.csv',index=False)
    stats=dict(experiment='E7.3',stage='free news acquisition only; no model training',collected_at_utc=now,sources=statuses,
        historical_probe=pd.read_sql_query("SELECT source,status,error,retry_after,fetched_utc FROM fetches WHERE source='gdelt_sep01' ORDER BY fetched_utc DESC LIMIT 1",con).to_dict('records'),
        article_versions=len(rows),unique_urls=len(latest),direct_stock_articles=len(matched),stocks_with_direct_articles=sorted({sid for value in matched.stock_ids for sid in value.split('|')}),
        published_min=latest.published_utc.dropna().min() if latest.published_utc.notna().any() else None,published_max=latest.published_utc.dropna().max() if latest.published_utc.notna().any() else None,
        strict_nov13_cutoff_utc=cutoff,strict_nov13_eligible_articles=len(asof(con,cutoff)),checks=tests,
        source_code_sha256=digest(Path(__file__).read_bytes()),limitations=['Latest RSS and official news lists are rolling windows, not complete historical archives; TSMC tag sampling overrepresents semiconductors.',
        'first_seen is local successful-fetch time of this content version. Cannot turn a later collection into a historical pre-open observation.',
        'GDELT seendate is index time, not verified original publication time; returned titles may be later versions.',
        'Alias and keyword tagging is heuristic; no sentiment/direction claim, no verified supplier relationships.',
        'No automatic scheduling was installed; rerun collector to accumulate snapshots. No full articles fetched, no paid API used.'])
    out=ROOT/'results/E7.3';out.mkdir(parents=True,exist_ok=True);(out/'collection_summary.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    (out/'matching_rules.json').write_text(json.dumps(dict(names=names,aliases=aliases,event_terms=TOPICS,sector_terms=SECTOR_TERMS),ensure_ascii=False,indent=2)+'\n')
    counts=[]
    for sid,name in names.items():counts.append(dict(id=sid,name=name,articles=int(matched.stock_ids.str.split('|',regex=False).map(lambda x:sid in x).sum())))
    pd.DataFrame(counts).to_csv(out/'stock_coverage.csv',index=False)
    print(json.dumps(stats,ensure_ascii=False,indent=2));print('MATCHED SAMPLE');print(matched[['published_utc','title','stock_ids','event_types','url']].head(8).to_string(index=False))

if __name__=='__main__':main()
