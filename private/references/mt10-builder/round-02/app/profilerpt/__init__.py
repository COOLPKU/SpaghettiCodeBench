

def make_frame(function, file, line, time):
    return {'frames': [{'function': function, 'file': file, 'line': line, 'time': time}]}

def report_duration(report):
    return sum(frame['time'] for frame in report['frames'])
