#!/usr/bin/env python3
"""Candidate: unscored clip archive + ttScore + explicit director decision -> Highlights.
No network access, no pre-rendered scored video, no hard-coded game or selection.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess as sp
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import ttvideo as core

FPS, RATE = 30, 48000
BASE_BLOB = '03687bc98526c54ca5e34fae66ade10c4a9ca633'
RE = re.compile(r'(\d{4}_\d{4}_g([1-9]\d*))_r(\d{2,})\.mp4\Z')
req = core.require


def write(path, obj):
    with Path(path).open('x', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + '\n')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def verify_core():
    b = Path(core.__file__).read_bytes()
    req(hashlib.sha1(f'blob {len(b)}\0'.encode() + b).hexdigest() == BASE_BLOB,
        'unexpected score component revision')


def ff(*args):
    return core.run('ffmpeg', '-nostdin', '-v', 'error', '-threads', '2', *args)


def extract(archive, directory):
    result = []
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        req(1 <= len(infos) <= 150, 'unsupported number of archive entries')
        req(len({i.filename for i in infos}) == len(infos), 'duplicate ZIP entry')
        req(sum(i.file_size for i in infos) <= 2 * 1024**3, 'archive too large for candidate')
        req(all(i.file_size > 0 and not i.is_dir() and RE.fullmatch(i.filename)
                and not (i.flag_bits & 1) for i in infos), 'unexpected ZIP entry')
        req(z.testzip() is None, 'ZIP CRC failure')
        for i in infos:
            m = RE.fullmatch(i.filename)
            n = int(m[3]); p = directory / i.filename
            with z.open(i) as a, p.open('xb') as b:
                while True:
                    block = a.read(1024 * 1024)
                    if not block: break
                    b.write(block)
            result.append((n, m[1], int(m[2]), p))
    result.sort(key=lambda x:x[0])
    req([i[0] for i in result] == list(range(1, len(result)+1)), 'clip numbering gap')
    req(len({i[1] for i in result}) == 1, 'mixed games')
    return result


def meta(p):
    d = core.probe(p)
    v = [s for s in d['streams'] if s['codec_type']=='video']
    a = [s for s in d['streams'] if s['codec_type']=='audio']
    req(len(v)==1 and len(a)==1, 'candidate requires one video and one audio stream')
    v,a = v[0],a[0]
    w,h = v['width'],v['height']
    req(w%2==h%2==0 and 0.75 <= min(w/478,h/270) and w*h <= 1920*1080,
        'unsupported geometry')
    req(v.get('sample_aspect_ratio','1:1') in ('1:1','N/A') and not v.get('tags',{}).get('rotate')
        and not any(s.get('rotation',0) for s in v.get('side_data_list',[])), 'unsupported SAR or rotation')
    times = core.timeline(p)
    end = float(v['start_time']) + float(v['duration'])
    ae = float(a['start_time']) + float(a['duration'])
    req(0 <= times[0] < .05 and abs(float(a['start_time'])-times[0]) < .05
        and times[-1] < end and abs(ae-end)<.05 and end-times[0]<=120,
        'unsupported stream timing')
    return dict(width=w,height=h,times=times,end=end,audio_end=ae)


def independent_score_check(report, game, lets, plan):
    """Use recorded verification states, not the core's derived point algorithm."""
    records=[r for r in report['rallies'] if r['gameNumber']==game]
    prev={'A':0,'B':0}; j=0
    prior={'A':0,'B':0}
    for g in range(1,game):
        last=[r for r in report['rallies'] if r['gameNumber']==g][-1]['verification']['scoreAfter']
        prior[max(last,key=last.get)]+=1
    for n,row in enumerate(plan[:-1],1):
        r=records[j]
        req(row['clip']==n and row['before']==prev and row['games']==prior
            and row['server']==r['verification']['server'] and row['let']==(n in lets), 'score cross-check mismatch')
        if n not in lets:
            prev=r['verification']['scoreAfter']; j+=1
        req(row['after']==prev,'score-after cross-check mismatch')
    req(j==len(records),'record count mismatch')
    prior[max(prev,key=prev.get)]+=1
    req(plan[-1]['before']==prev and plan[-1]['games']==prior and plan[-1]['server'] is None,'final state mismatch')


def catalog(archive, report_path, game, lets, tail_start, tail_observation, directory):
    verify_core()
    files=extract(archive,directory)
    req(files[0][2]==game,'game mismatch')
    report=load(report_path)
    req(report['match']['date']==dt.datetime.strptime(files[0][1][:9],'%Y_%m%d').date().isoformat(),'date mismatch')
    plan=core.score_plan(report,game,len(files),lets)
    independent_score_check(report,game,lets,plan)
    rows=[]; metas={}; geometry=None
    for n,prefix,g,p in files:
        m=meta(p); metas[n]=m
        wh=(m['width'],m['height'])
        req(geometry is None or geometry==wh,'mixed resolutions')
        geometry=wh
        rows.append(dict(clip=n,source=p.name,sha256=core.digest(p),frames=len(m['times']),
                         first_time=m['times'][0],end_time=m['end'],score=plan[n-1]))
    final=None
    if tail_start is not None:
        req(type(tail_start) is int and 0<tail_start<len(metas[len(files)]['times']) and tail_observation.strip(),
            'explicit tail frame and observation required')
        m=metas[len(files)]; secs=m['end']-m['times'][tail_start]
        req(0<secs<=3.1,'tail exceeds 3 seconds')
        final=dict(clip=len(files),start_frame=tail_start,end_frame=rows[-1]['frames'],
                   duration_s=secs,observation=tail_observation,score=plan[-1])
    else:
        req(not tail_observation,'tail observation without boundary')
    data=dict(schema='ttvideo.highlights.catalog/1',source_zip_sha256=core.digest(archive),
              report_sha256=core.digest(report_path),core_blob=BASE_BLOB,game=game,lets=lets,
              width=geometry[0],height=geometry[1],clips=rows,final_interval=final,final_score=plan[-1])
    return data,report,files,metas


def decision(catalog_path, selection, include_final, rationale, actor):
    c=load(catalog_path)
    req(c['schema']=='ttvideo.highlights.catalog/1','unknown catalog schema')
    req(0<len(selection)<=50 and len(selection)==len(set(selection)) and
        all(type(n) is int and 1<=n<=len(c['clips']) for n in selection),'invalid selection')
    req(bool(rationale.strip()) and bool(actor.strip()),'decision rationale and actor required')
    req(not include_final or c['final_interval'] is not None,'no observed final interval in supplied footage')
    # The director selects whole clips; a separately supplied final interval is never a rally.
    return dict(schema='ttvideo.highlights.decision/1',catalog_sha256=core.digest(catalog_path),
                clips=selection,include_final=include_final,rationale=rationale,actor=actor,
                score_overlay='required',speed=1,transition='cut',audio='source')


def video_filter(a,b,n):
    return (f'trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,'
            f'fps={FPS}:start_time=0:round=near,tpad=stop_mode=clone:stop=1,trim=end_frame={n},'
            f'setpts=N/({FPS}*TB),setsar=1,format=yuv420p')


def audio_filter(start,end,n):
    return (f'atrim=start={start:.9f}:end={end:.9f},asetpts=PTS-STARTPTS,aresample={RATE},'
            f'aformat=sample_fmts=fltp:sample_rates={RATE}:channel_layouts=stereo,apad,'
            f'atrim=end_sample={n*RATE//FPS},asetpts=N/SR/TB')


def verify_render(target, spans, width, height):
    """Compare all decoded frames against raw source + core-generated overlay.
    Audio correlation uses separately decoded normalized source per span.
    Not an independent editorial or subjective A/V review.
    """
    num=sum(x['frames'] for x in spans)
    data=core.verify(target,num)
    v=next(x for x in data['streams'] if x['codec_type']=='video')
    a=next(x for x in data['streams'] if x['codec_type']=='audio')
    req(v['avg_frame_rate']=='30/1' and v['codec_name']=='h264' and a['codec_name']=='aac'
        and (v['width'],v['height'])==(width,height) and abs(float(v['duration'])-num/FPS)<.001
        and abs(float(a['duration'])-float(v['duration']))<.05,'output format/timing mismatch')
    times=core.timeline(target)
    req(len(times)==num and all(abs(t-i/FPS)<.00001 for i,t in enumerate(times)), 'output PTS mismatch')
    size=width*height*3
    cmd=['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(target),'-an','-threads','1','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-']
    actual=sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.DEVNULL)
    evidence=[]
    try:
        for span in spans:
            png=span['image']; mask=np.asarray(png)[:,:,3]>0
            alpha=np.asarray(png)[:,:,3:4].astype(np.float32)/255
            rgb=np.asarray(png)[:,:,:3].astype(np.float32)
            src=sp.Popen(['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(span['path']),'-an',
                          '-vf',span['vf'],'-threads','1','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE,stderr=sp.DEVNULL)
            worst_bg=worst_overlay=0.
            try:
                for _ in range(span['frames']):
                    b=src.stdout.read(size); c=actual.stdout.read(size)
                    req(len(b)==len(c)==size,'decoded frame count mismatch')
                    raw=np.frombuffer(b,dtype=np.uint8).reshape(height,width,3).astype(np.float32)
                    out=np.frombuffer(c,dtype=np.uint8).reshape(height,width,3).astype(np.float32)
                    err=np.abs(out-(raw*(1-alpha)+rgb*alpha))
                    worst_bg=max(worst_bg,float(err[~mask].mean()))
                    worst_overlay=max(worst_overlay,float(err[mask].mean()))
                req(not src.stdout.read(1) and src.wait()==0,'source frame count mismatch')
            finally:
                if src.poll() is None: src.kill();src.wait()
                src.stdout.close()
            req(worst_bg<10 and worst_overlay<18,'frame/overlay mismatch')
            evidence.append(dict(clip=span['clip'],phase=span['phase'],frames=span['frames'],
                                 max_frame_background_rgb_mae=round(worst_bg,3),max_frame_overlay_rgb_mae=round(worst_overlay,3)))
        req(not actual.stdout.read(1) and actual.wait()==0,'extra output frames')
    finally:
        if actual.poll() is None: actual.kill();actual.wait()
        actual.stdout.close()
    # Decode audio once, compare source correlation on interior windows (avoid AAC edge transients).
    pcm=np.frombuffer(ff('-i',target,'-vn','-ar',RATE,'-ac',2,'-f','s16le','-'),dtype='<i2').reshape(-1,2)
    offset=0
    for e,span in zip(evidence,spans):
        src=np.frombuffer(ff('-i',span['path'],'-vn','-af',span['af'],'-ar',RATE,'-ac',2,'-f','s16le','-'),dtype='<i2').reshape(-1,2)
        n=span['frames']*RATE//FPS
        req(len(src)==n and len(pcm)>=offset+n,'audio sample count mismatch')
        pad=min(2048,n//8); x=src[pad:n-pad].astype(np.float64).ravel();y=pcm[offset+pad:offset+n-pad].astype(np.float64).ravel()
        x-=x.mean();y-=y.mean();den=np.linalg.norm(x)*np.linalg.norm(y)
        if den>1:
            corr=float(np.dot(x,y)/den);req(corr>.90,'audio correlation mismatch')
            e['audio_correlation']=round(corr,5)
        else:
            req(np.max(np.abs(y))<100,'silence mismatch');e['audio_correlation']='silence'
        offset+=n
    return dict(frames=num,duration_s=num/FPS,streams='H.264 + AAC',checks=evidence)


def render(archive,report_path,catalog_path,decision_path,out):
    c=load(catalog_path); d=load(decision_path)
    req(d==decision(catalog_path,d['clips'],d['include_final'],d['rationale'],d['actor']),'invalid decision contract')
    req(type(d['include_final']) is bool,'invalid final flag')
    final=c['final_interval']
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        expected,report,files,metas=catalog(archive,report_path,c['game'],c['lets'],
            final['start_frame'] if final else None,final['observation'] if final else '',root)
        req(c==expected,'catalog/source mismatch')
        specs=[(n,'rally',0,final['start_frame'] if final and n==final['clip'] else c['clips'][n-1]['frames'],c['clips'][n-1]['score']) for n in d['clips']]
        if d['include_final']:
            specs.append((final['clip'],'final',final['start_frame'],final['end_frame'],final['score']))
        width,height=c['width'],c['height']; spans=[]; inputs=[]; filters=[]
        for k,(n,phase,a,b,state) in enumerate(specs):
            p=files[n-1][3];m=metas[n];start=m['times'][a];end=m['times'][b] if b<len(m['times']) else m['end']
            count=max(1,round((end-start)*FPS))
            req(end>start and end-m['audio_end']<.05,'unsupported span')
            image=core.overlay(state,report['match'],width,height); png=root/f'overlay_{k}.png';image.save(png)
            vf=video_filter(a,b,count); af=audio_filter(start,end,count)
            inputs+=['-i',p,'-i',png]
            filters += [f'[{2*k}:v]{vf}[base{k}];[base{k}][{2*k+1}:v]overlay=0:0:format=auto,format=yuv420p[v{k}]',f'[{2*k}:a]{af}[a{k}]']
            spans.append(dict(clip=n,phase=phase,path=p,frames=count,vf=vf,af=af,image=image,
                              start_frame=a,end_frame=b,start_time=start,end_time=end,score=state))
        filters.append(''.join(f'[v{k}][a{k}]' for k in range(len(spans)))+f'concat=n={len(spans)}:v=1:a=1[vout][aout]')
        out.mkdir(parents=True,exist_ok=False)
        target=out/'highlights.mp4'
        ff('-n',*inputs,'-filter_complex_threads','1','-filter_complex',';'.join(filters),'-map','[vout]','-map','[aout]',
           '-map_metadata','-1','-map_chapters','-1','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p',
           '-fps_mode','cfr','-r',FPS,'-threads','2','-c:a','aac','-b:a','192k','-ar',RATE,'-ac','2','-movflags','+faststart',target)
        e=verify_render(target,spans,width,height)
        write(out/'evidence.json',dict(status='PASS_MACHINE_CHECKS_ONLY',source_zip_sha256=c['source_zip_sha256'],
            report_sha256=c['report_sha256'],catalog_sha256=core.digest(catalog_path),decision_sha256=core.digest(decision_path),
            core_blob=BASE_BLOB,output_sha256=core.digest(target),
            source_spans=[{k:s[k] for k in ('clip','phase','frames','start_frame','end_frame','start_time','end_time','score')} for s in spans],
            final_interval_source_seconds=final['duration_s'] if d['include_final'] else None,**e))
    return target


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('prepare'); a.add_argument('--clips',type=Path,required=True);a.add_argument('--report',type=Path,required=True)
    a.add_argument('--game',type=int,required=True);a.add_argument('--lets',nargs='*',type=int,required=True)
    a.add_argument('--tail-start-frame',type=int);a.add_argument('--tail-observation',default='');a.add_argument('--out',type=Path,required=True)
    a=sub.add_parser('decide');a.add_argument('--catalog',type=Path,required=True);a.add_argument('--select',nargs='+',type=int,required=True)
    a.add_argument('--include-final',action='store_true');a.add_argument('--rationale',required=True);a.add_argument('--actor',required=True);a.add_argument('--out',type=Path,required=True)
    a=sub.add_parser('render');a.add_argument('--clips',type=Path,required=True);a.add_argument('--report',type=Path,required=True)
    a.add_argument('--catalog',type=Path,required=True);a.add_argument('--decision',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.cmd=='prepare':
        with tempfile.TemporaryDirectory() as td:
            c,*_=catalog(a.clips,a.report,a.game,a.lets,a.tail_start_frame,a.tail_observation,Path(td))
            write(a.out,c)
    elif a.cmd=='decide':write(a.out,decision(a.catalog,a.select,a.include_final,a.rationale,a.actor))
    else:print(render(a.clips,a.report,a.catalog,a.decision,a.out))

if __name__=='__main__':main()
