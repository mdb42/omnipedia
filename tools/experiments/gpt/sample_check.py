"""Which words and phrases in the walkthrough's generated samples occur in the training text.

The samples are quoted from the walkthrough (section 5.15); the model that produced them is
not rerun here. A sequence that never occurs in the text was composed by the model from
smaller pieces rather than copied.

    python sample_check.py [path/to/input.txt]
"""
import re
import sys

from dataset_stats import load

PHRASES = [
    'To be, or not to be', 'that is the question', 'HAMLET', 'Hamlet',
    'Friends, Romans', 'Words without thoughts',
    "suspicion'd", 'fallows', 'fallow', 'expectantly', 'unpleased', 'bleeding love',
    'Welcome, I bid', 'drunk with', 'perfect request', 'Romeo', 'GLOUCESTER:', 'BRUTUS:', 'Lord Mayor:',
    'that is the earth', 'that is the fruit', 'that is the point', 'that is the',
]


def main():
    text = load(sys.argv[1] if len(sys.argv) > 1 else None)
    n = int(0.9 * len(text))
    for p in PHRASES:
        print(f'{p!r:28} total {text.count(p):4}  in training part {text[:n].count(p):4}')
    words = set(w.lower() for w in re.findall(r"[A-Za-z']+", text[:n]))
    sample = """These art but bleeding love, these words: Welcome, I bid thee, Romeo
I mean to live as I am, drunk with thee, And spelling the rest in honor
I know a perfect request, but I have not need
In suspicion'd applaud unpleased, In rain, expectantly to steel death's bones;
And three fallows I leave and behold thy infection Rid me of size, and not another dream"""
    novel = sorted({w.lower() for w in re.findall(r"[A-Za-z']+", sample) if w.lower() not in words})
    print('words in the first two samples not in the training text (ignoring case):', novel)


if __name__ == '__main__':
    main()
