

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

def summarize(report):
    return {'frame_count': len(report['frames']), 'total_time': sum(f['time'] for f in report['frames'])}
