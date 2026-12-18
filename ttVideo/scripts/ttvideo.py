"""ttVideo 0.2.0 candidate: local deterministic stages; AI supplies observed boundaries."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import zipfile

VERSION = '0.2.0'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def run(*args):
    return sp.check_output([str(x) for x in args], stderr=sp.PIPE)


def probe(path):
    return json.loads(run('ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path))


def timeline(path):
    data = json.loads(run('ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_frames', '-show_entries', 'frame=best_effort_timestamp_time', '-of', 'json', path))
    times = [float(f['best_effort_timestamp_time']) for f in data['frames']]
    require(len(times) > 1 and all(b > a for a, b in zip(times, times[1:])), 'unsupported frame timestamps')
    return times


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest() if hasattr(hashlib, 'file_digest') else hashlib.sha256(f.read()).hexdigest()


def validate_manifest(m, count):
    p = m['prefix']
    require(isinstance(p, str) and re.fullmatch(r'\d{4}_\d{4}_g[1-9]\d*', p), 'invalid prefix')
    dt.datetime.strptime(p[:9], '%Y_%m%d')
    require(m['schema'] == 1 and isinstance(m['complete'], bool), 'invalid manifest schema')
    prev = 0
    rows = m['rallies']
    require(isinstance(rows, list) and rows, 'no rallies')
    for i, row in enumerate(rows, 1):
        a, b = row['start'], row['end']
        require(row['number'] == i and type(a) is int and type(b) is int and prev <= a < b <= count, 'invalid rally order/bounds')
        require(isinstance(row['observation'], str) and row['observation'].strip(), 'missing observation')
        prev = b
    end = m['final_end']
    require(type(end) is int and prev <= end <= count and (m['complete'] or end == prev), 'invalid final interval')
    return rows


def score_plan(report, game, clip_count, lets):
    require(report['format'] == 'ttscore-match' and report['schemaVersion'] == 1, 'unsupported report')
    match = report['match']
    require(match['handicap']['enabled'] is False, 'handicap unsupported')
    first = match['initialServer']
    require(first in ('A','B') and game >= 1, 'invalid initial server/game')
    require(type(match['bestOf']) is int and match['bestOf'] > 0 and match['bestOf'] % 2 == 1, 'invalid bestOf')
    target = match['bestOf']//2 + 1
    other = lambda k: 'B' if k == 'A' else 'A'
    games = dict(A=0, B=0)
    plan = []
    require(all(type(n) is int and 1 <= n <= clip_count for n in lets) and len(lets) == len(set(lets)), 'invalid lets')
    require(all(type(r['gameNumber']) is int and r['gameNumber'] > 0 for r in report['rallies']), 'invalid game numbers')
    nums = [r['gameNumber'] for r in report['rallies']]
    require(nums == sorted(nums), 'report order')
    won = lambda s: max(s.values()) >= 11 and abs(s['A'] - s['B']) >= 2
    for g in range(1, game + 1):
        require(max(games.values()) < target, 'match finished before target game')
        score = dict(A=0, B=0)
        records = [r for r in report['rallies'] if r['gameNumber'] == g]
        if g == game:
            require(len(records) == clip_count - len(lets), 'clip/report count mismatch')
            order = range(1, clip_count + 1)
        else:
            order = range(1, len(records) + 1)
        j = 0
        initial = first if g % 2 else other(first)
        for n in order:
            require(not won(score), 'event after game finished')
            total = sum(score.values())
            switch = total // 2 if total < 20 else 10 + total - 20
            server = initial if switch % 2 == 0 else other(initial)
            before = score.copy()
            let = g == game and n in lets
            if not let:
                r = records[j]
                require(r['rallyNumber'] == j + 1 and r['winner'] in ('A', 'B'), 'invalid rally record')
                require(r['verification']['server'] == server, 'server mismatch')
                score[r['winner']] += 1
                require(r['verification']['scoreAfter'] == score, 'score mismatch')
                j += 1
            if g == game:
                plan.append(dict(clip=n, server=server, before=before, after=score.copy(), games=games.copy(), let=let))
        require(j == len(records) and won(score), 'game incomplete')
        games[max(score, key=score.get)] += 1
    require(max(games.values()) <= target, 'invalid match score')
    plan.append(dict(clip=None, server=None, before=score.copy(), after=score.copy(), games=games.copy(), phase='final'))
    return plan


def overlay(row, match, width, height):
    from PIL import Image, ImageDraw, ImageFont
    scale = min(width / 478, height / 270)
    require(scale >= 0.75, 'resolution too small')
    p = lambda x: round(x * scale)
    image = Image.new('RGBA', (width, height))
    d = ImageDraw.Draw(image)
    regular = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    bold = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    font = ImageFont.truetype(regular, p(7))
    num = ImageFont.truetype(bold, p(7))
    gray, white, black = (75,80,90,255), (255,255,255,255), (21,21,21,255)
    # Anchor to bottom left; retain accepted geometry at 478x270.
    yoff = height - p(270)
    for i, k in enumerate('AB'):
        y = 229 + 17*i
        for x, x2, c in [(8,115,gray),(120,141,gray),(144,165,white)]:
            d.rectangle((p(x),yoff+p(y),p(x2),yoff+p(y+14)),fill=c)
        if row['server'] == k:
            d.ellipse((p(14),yoff+p(y+4),p(20),yoff+p(y+10)),fill=white)
        name = match['players'][k]['name']
        require(isinstance(name,str) and name.strip() and not any(ord(c)<32 for c in name) and d.textlength(name,font=font) <= p(85), 'name does not fit')
        d.text((p(26),yoff+p(y+7)),name,font=font,fill=white,anchor='lm')
        for x, value, color in [(130.5,row['games'][k],white),(154.5,row['before'][k],black)]:
            require(0 <= value <= 99, 'score does not fit')
            d.text((x*scale,yoff+p(y+7)),str(value),font=num,fill=color,anchor='mm')
    date = dt.date.fromisoformat(match['date'])
    months = 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()
    text = f'{date.day} {months[date.month-1]} {date.year}'
    right = p(8)+int(d.textlength(text,font=font)+p(12)+0.999)-1
    d.rectangle((p(8),yoff+p(212),right,yoff+p(226)),fill=white)
    d.text((p(14),yoff+p(219)),text,font=font,fill=black,anchor='lm')
    d.text((width-p(8),yoff+p(260)),'ttVideo '+VERSION,font=ImageFont.truetype(regular,p(6)),fill=white,anchor='rb')
    return image


def encode(source, target, a, b, times, duration, audio, image=None):
    start = times[a]; end = times[b] if b < len(times) else duration
    require(end > start, 'invalid time interval')
    args = ['ffmpeg','-nostdin','-v','error','-n','-i',source]
    if image is not None:
        args += ['-i',image]
    vf = f'[0:v:0]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS'
    vf += '[trim];[trim][1:v:0]overlay=0:0:format=auto,format=yuv420p[v]' if image is not None else ',format=yuv420p[v]'
    if audio:
        vf += f';[0:a:0]atrim=start={start:.9f}:end={end:.9f},asetpts=PTS-STARTPTS[a]'
    args += ['-filter_complex_threads','1','-filter_complex',vf,'-map','[v]']
    if audio:
        args += ['-map','[a]','-c:a','aac','-b:a','192k']
    args += ['-c:v','libx264','-preset','fast','-crf','17','-threads','2','-bf','0','-fps_mode','passthrough','-enc_time_base','1:90000','-video_track_timescale','90000','-movflags','+faststart',target]
    run(*args)
    data = verify(target, b-a)
    actual = timeline(target) if b-a > 1 else [0.]
    require(all(abs((x-actual[0])-(y-start)) < 0.002 for x,y in zip(actual,times[a:b])), 'clip frame timing mismatch')
    require(any(x['codec_type']=='audio' for x in data['streams']) == audio, 'audio stream mismatch')


def verify(path, expected):
    data = probe(path)
    video = next(x for x in data['streams'] if x['codec_type']=='video')
    require(int(video['nb_frames']) == expected, 'frame count mismatch')
    run('ffmpeg','-nostdin','-v','error','-xerror','-i',path,'-f','null','-')
    return data


def execute(mode, source, m, out, report=None, lets=None):
    source = Path(source).resolve(); out = Path(out).resolve()
    data = probe(source)
    video = next(x for x in data['streams'] if x['codec_type']=='video')
    times = timeline(source)
    require(abs(times[0]) < 0.001, 'nonzero source start unsupported')
    duration = float(video.get('duration', data['format']['duration']))
    audios = [x for x in data['streams'] if x['codec_type']=='audio']
    audio = bool(audios)
    require(sum(x['codec_type']=='video' for x in data['streams']) == 1 and len(audios)<=1, 'multiple video/audio streams unsupported')
    require(video['width']%2==0 and video['height']%2==0 and not video.get('tags',{}).get('rotate') and not any(x.get('rotation',0) for x in video.get('side_data_list',[])), 'unsupported dimensions/rotation')
    require(not audio or abs(float(audios[0].get('start_time','0'))) < 0.05, 'audio offset unsupported')
    rows = validate_manifest(m,len(times))
    require(digest(source)==m['source_sha256'], 'source hash mismatch')
    prefix = m['prefix']; last = rows[-1]['end']; tail = m['final_end']
    boundary = lambda n: times[n] if n < len(times) else duration
    require(boundary(tail)-boundary(last) <= 3.1, 'final interval exceeds three seconds')
    if m['complete']:
        require(tail == len(times) or boundary(tail)-boundary(last) >= 2.99, 'final extension too short with source remaining')
    if mode=='mount':
        require(m['complete'] and report is not None and lets is not None, 'confirmed complete game, report and lets required')
        game=int(prefix.split('_g')[1]); date=dt.datetime.strptime(prefix[:9],'%Y_%m%d').date().isoformat()
        require(report['match']['date']==date, 'date mismatch')
        plan=score_plan(report,game,len(rows),lets)
        images=[overlay(r,report['match'],video['width'],video['height']) for r in plan]
    out.mkdir(parents=True,exist_ok=False)
    (out/'boundaries.json').write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf-8')
    evidence=dict(source_sha256=m['source_sha256'], version=VERSION, final_seconds=boundary(tail)-boundary(last), files=[])
    if mode=='cut':
        with zipfile.ZipFile(out/(prefix+'.zip'),'x',compression=zipfile.ZIP_STORED) as z:
            for i,r in enumerate(rows,1):
                p=out/f'{prefix}_r{i:02}.mp4'; b=tail if i==len(rows) else r['end']
                encode(source,p,r['start'],b,times,duration,audio)
                z.write(p,p.name); evidence['files'].append(dict(name=p.name,sha256=digest(p),frames=b-r['start']))
        with zipfile.ZipFile(out/(prefix+'.zip')) as z: require(z.testzip() is None,'ZIP CRC failure')
    else:
        (out/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
        segments=[]; spans=[(r['start'],r['end']) for r in rows]
        if tail>last: spans.append((last,tail))
        for i,(a,b) in enumerate(spans):
            png=out/f'segment_{i:04}.png'; p=out/f'segment_{i:04}.mp4'; images[i].save(png)
            encode(source,p,a,b,times,duration,False,png); segments.append(p)
        lengths=[boundary(b)-boundary(a) for a,b in spans]
        listing=out/'concat.txt'; listing.write_text(''.join(f"file '{p.name}'\nduration {t:.9f}\n" for p,t in zip(segments,lengths)))
        target=out/(prefix+'_score.mp4')
        args=['ffmpeg','-nostdin','-v','error','-n','-f','concat','-safe','1','-i',listing]
        if audio:
            args+=['-i',source]
            filters=[f'[1:a:0]atrim=start={boundary(a):.9f}:end={boundary(b):.9f},asetpts=PTS-STARTPTS,apad,atrim=duration={t:.9f}[a{i}]' for i,((a,b),t) in enumerate(zip(spans,lengths))]
            filters+=[''.join(f'[a{i}]' for i in range(len(segments)))+f'concat=n={len(segments)}:v=0:a=1[a]']
            args+=['-filter_complex_threads','1','-filter_complex',';'.join(filters),'-map','0:v:0','-map','[a]','-c:a','aac','-b:a','192k']
        else: args+=['-map','0:v:0']
        args+=['-c:v','copy','-movflags','+faststart',target]; run(*args)
        expected=sum(b-a for a,b in spans); final=verify(target,expected)
        actual=timeline(target); offset=0.; idx=0
        for (a,b),length in zip(spans,lengths):
            require(all(abs(actual[idx+j]-(offset+times[k]-times[a]))<0.003 for j,k in enumerate(range(a,b))), 'montage frame timing mismatch')
            offset+=length; idx+=b-a
        require(any(x['codec_type']=='audio' for x in final['streams']) == audio, 'final audio stream mismatch')
        evidence['files'].append(dict(name=target.name,sha256=digest(target),frames=expected))
        evidence['overlay_review']='required: inspect each state in final MP4 against plan; not automated by this command'
    (out/'evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    return evidence


def main():
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['inspect','cut','mount']); p.add_argument('source',type=Path); p.add_argument('--boundaries',type=Path); p.add_argument('--out',type=Path); p.add_argument('--report',type=Path); p.add_argument('--lets',nargs='*',type=int)
    a=p.parse_args()
    if a.mode=='inspect':
        print(json.dumps(dict(source_sha256=digest(a.source),probe=probe(a.source),frame_times=timeline(a.source)),ensure_ascii=False)); return
    require(a.boundaries and a.out,'boundaries and new output directory required')
    load=lambda path: json.loads(path.read_text(encoding='utf-8'))
    print(json.dumps(execute(a.mode,a.source,load(a.boundaries),a.out,load(a.report) if a.report else None,a.lets),ensure_ascii=False))


if __name__=='__main__': main()
