

def make_frame(function, file, line, time):
    return {'frames': [{'function': function, 'file': file, 'line': line, 'time': time}]}

def report_duration(report):
    return sum(frame['time'] for frame in report['frames'])

def validate_report(report):
    if not isinstance(report, dict) or not isinstance(report.get('frames'), list): raise ValueError('invalid report')
    for frame in report['frames']:
        if not isinstance(frame, dict) or not {'function','file','line','time'} <= frame.keys() or not isinstance(frame['function'],str) or not frame['function'] or frame['time'] < 0: raise ValueError('invalid frame')
    return report

def make_report(frames):
    return {'frames': list(frames)}

def _fold(name, ignore_case):
    return name.casefold() if ignore_case else name

def _check_ignore_case(ignore_case):
    if not isinstance(ignore_case, bool): raise ValueError('ignore_case must be a bool')

def summarize(report, *, ignore_case=False):
    _check_ignore_case(ignore_case)
    times={}
    for f in report['frames']:
        key=_fold(f['function'], ignore_case)
        times[key]=times.get(key,0)+f['time']
    return {'frame_count':len(report['frames']),'total_time':sum(f['time'] for f in report['frames']),'function_times':times}

def function_summary(report, limit=None, *, ignore_case=False):
    _check_ignore_case(ignore_case)
    if limit is not None and (not isinstance(limit,int) or isinstance(limit,bool) or limit<0): raise ValueError('invalid limit')
    totals={}
    for f in report['frames']:
        key=_fold(f['function'], ignore_case)
        totals[key]=totals.get(key,0)+f['time']
    rows=sorted(totals.items(),key=lambda item:(-item[1],item[0]))
    return rows if limit is None else rows[:limit]

def filter_function(report, name, *, ignore_case=False):
    _check_ignore_case(ignore_case)
    wanted=_fold(name, ignore_case)
    return {'frames':[f for f in report['frames'] if _fold(f['function'], ignore_case)==wanted]}

def filter_file(report, suffix):
    return {'frames':[f for f in report['frames'] if f['file'].endswith(suffix)]}

def filter_min_time(report, threshold):
    return {'frames':[f for f in report['frames'] if f['time']>=threshold]}

def order_frames(report):
    return {'frames':sorted(report['frames'],key=lambda f:-f['time'])}

def render_text(report):
    total=sum(f['time'] for f in report['frames'])
    return f'Profile report\nTotal: {total}\n' + '\n'.join(f"{f['function']} {f['file']}:{f['line']} {f['time']}" for f in report['frames'])

def render_json(report, indent=None, sort_keys=True):
    import json
    return json.dumps(report, sort_keys=sort_keys, ensure_ascii=False, indent=indent)

def render_speedscope(report):
    import json
    labels=list(dict.fromkeys(f"{f['function']} ({f.get('file','')}:{f.get('line','')})" for f in report['frames']))
    ids={n:i for i,n in enumerate(labels)}
    samples=[[ids[f"{f['function']} ({f.get('file','')}:{f.get('line','')})"]] for f in report['frames']]
    return json.dumps({'$schema':'https://www.speedscope.app/file-format-schema.json','shared':{'frames':[{'name':n} for n in labels]},'profiles':[{'type':'sampled','name':'Profile','unit':'seconds','startValue':0,'endValue':sum(f['time'] for f in report['frames']),'samples':samples,'weights':[f['time'] for f in report['frames']]}],'activeProfileIndex':0})

def validate_speedscope(document):
    import math
    for profile in document.get('profiles', []):
        if profile.get('type') != 'sampled':
            continue
        weights = profile.get('weights', [])
        if len(weights) != len(profile.get('samples', [])):
            raise ValueError('sample and weight counts differ')
        if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in weights):
            raise ValueError('invalid sample weight')
    return document

def render(report, format='text'):
    if format=='text': return render_text(report)
    if format=='json': return render_json(report)
    if format=='speedscope': return render_speedscope(report)
    raise ValueError('unknown format')

def load_report(path):
    import json
    from pathlib import Path
    try: data=json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError,json.JSONDecodeError) as exc: raise ValueError(f'cannot load report: {exc}') from exc
    return validate_report(data)

def write_report(path, report, format='text', *, exclusive=False):
    from pathlib import Path
    target = Path(path)
    text = render(report, format)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('x' if exclusive else 'w', encoding='utf-8') as stream:
        stream.write(text)
    return target

def build_parser():
    import argparse
    p=argparse.ArgumentParser(description='Render a supplied profile report')
    p.add_argument('input')
    p.add_argument('-o','--output',default='-')
    p.add_argument('--format',choices=['text','json','speedscope'],default='text')
    p.add_argument('--function')
    p.add_argument('--top',type=int)
    p.add_argument('--summary',action='store_true')
    p.add_argument('--ignore-case',action='store_true')
    return p

def main(argv=None):
    args=build_parser().parse_args(argv)
    report=load_report(args.input)
    fold=args.ignore_case
    if getattr(args,'function',None) is not None: report=filter_function(report,args.function,ignore_case=fold)
    if getattr(args,'top',None) is not None:
        chosen={name for name,time in function_summary(report,limit=args.top,ignore_case=fold)}
        report={'frames':[f for f in report['frames'] if _fold(f['function'], fold) in chosen]}
    text='\n'.join(f'{name}: {time}' for name,time in function_summary(report,ignore_case=fold))
    if getattr(args,'output','-')=='-': print(text)
    else:
        from pathlib import Path
        Path(args.output).write_text(text,encoding='utf-8')
    return 0
