"""Seeded synthetic long conversations with planted facts, for the library article compacting-conversation-history.

Standard library only. `make_conversation(seed)` returns one conversation: a list of messages (user and assistant
alternating, the user first) and the facts planted in it, each with the message index of every statement, its kind
and its current and earlier values. The same seed always gives the same conversation.

Design
------
A conversation has T_USER = 120 user messages, each followed by an assistant message (240 messages). The filler is
small talk built from template sentences that contain no names, numbers, dates or codes, so a planted value cannot be
guessed from the filler and cannot be matched by accident. Each conversation plants 16 facts drawn without
replacement from 24 attributes of the user's life, each with its own pool of values (invented names, codes, numbers,
days and times):

- 8 stated once ("once"),
- 4 stated and later changed ("updated"): the new value is announced without repeating the old one,
- 4 stated and later corrected ("corrected"): the user says the earlier value was wrong and names both.

A fact is stated inside a user message, after a filler sentence; the assistant's reply acknowledges it without
repeating the value, so each value occurs in the text exactly where it is planted. The latest statement of the
facts falls at user turns spread evenly over the conversation (a seeded shuffle of 16 evenly spaced slots with
jitter), so their ages at the end of the conversation cover its whole length. For a changed fact the first statement
comes 8 to 40 user turns before the change.

At the end each fact is asked about once ("Quick question: what is <attribute>? Answer with just the <kind>.").
"""
import random
import re

T_USER = 120
N_ONCE, N_UPDATED, N_CORRECTED = 8, 4, 4

FIRST = ['Marisol', 'Thaddeus', 'Ingrid', 'Oswin', 'Perpetua', 'Leopold', 'Henrike', 'Casimir', 'Zinnia',
         'Bartholomew', 'Odalys', 'Fenwick', 'Rosalind', 'Ignatius', 'Wilhelmina', 'Lazarus', 'Ottilie', 'Ambrose',
         'Clementine', 'Evander', 'Philippa', 'Ulrich', 'Seraphina', 'Desmond', 'Agatha', 'Florian', 'Imelda',
         'Cornelius', 'Beatrix', 'Montague', 'Isolde', 'Barnaby', 'Leocadia', 'Quentin', 'Hortense', 'Ezekiel']
SURNAME = ['Abernathy', 'Okonkwo', 'Vasquez-Lind', 'Thistlewood', 'Marchetti', 'Haverford', 'Lindqvist',
           'Szabo', 'Pemberton', 'Achterberg', 'Kowalczyk', 'Delacroix', 'Rasmussen', 'Iwasaki', 'Fairweather',
           'Oyelaran', 'Grimaldi', 'Holloway', 'Nakashima', 'Brandvold', 'Castellanos', 'Wetherby']
CODENAME = ['Bluefin', 'Kestrel', 'Juniper', 'Marigold', 'Tamarack', 'Cobalt', 'Halcyon', 'Sorrel', 'Quillon',
            'Nimbus', 'Larkspur', 'Basalt', 'Wren', 'Saffron', 'Obsidian', 'Thimble', 'Galleon', 'Fennel']
COLOR = ['ochre', 'teal', 'mauve', 'sage green', 'terracotta', 'periwinkle', 'mustard yellow', 'slate blue',
         'burgundy', 'coral', 'charcoal', 'lavender', 'olive', 'apricot', 'cerulean', 'plum']
TEA = ['genmaicha', 'rooibos', 'lapsang souchong', 'hojicha', 'yerba mate', 'darjeeling', 'sencha', 'pu-erh',
       'chamomile', 'tulsi', 'gunpowder green', 'assam', 'oolong', 'hibiscus']
HOTEL = ['the Albatross Inn', 'the Casa Verdelho', 'the Hotel Miradouro', 'the Lantern House', 'the Pensao Azulejo',
         'the Quinta Solar', 'the Hotel Tremoco', 'the Corvo Suites', 'the Hotel Alfaia', 'the Ribeira Lofts']
BOOK = ['The Salt Cartographer', 'A Lamp for Orrin', 'The Glass Orchard', 'Nine Winters in Vesk',
        'The Patient Tide', 'Ashes of Morrow Lane', 'The Clockmaker\'s Fugue', 'Under the Copper Moon',
        'The Weight of Feathers', 'Letters from Halvard', 'The Quiet Engine', 'A Map of Small Rivers']
RESTAURANT = ['Osteria Fumo', 'the Brass Pelican', 'Casa Moreno', 'Little Saigon Grill', 'the Juniper Table',
              'Bistro Valmont', 'the Red Heron', 'Taverna Kalos', 'the Blue Lantern', 'Cafe Ostrava']
STREET = ['Wexford Lane', 'Galloway Street', 'Pemberly Road', 'Hollis Avenue', 'Marrow Court', 'Linden Crescent',
          'Thornbury Way', 'Quarry Hill Road', 'Ashgrove Terrace', 'Fennimore Street', 'Cobble Row']
CAFE = ['Cafe Lumen', 'the Daily Grind', 'Bean and Bramble', 'Cafe Sirocco', 'the Copper Kettle',
        'Grounds for Joy', 'Cafe Petrichor', 'the Roasted Owl', 'Kaffe Fjord']
WORD = ['pumpernickel', 'zeppelin', 'marmalade', 'quokka', 'gondola', 'tamarind', 'xylophone', 'kumquat',
        'blunderbuss', 'pistachio', 'harmonica', 'nectarine', 'walrus', 'origami']
DAY = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
MONTH = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
         'November', 'December']


def _digits(n):
    return lambda r: str(r.randint(10 ** (n - 1), 10 ** n - 1))


def _plate(r):
    return ''.join(r.choice('BCDFGHJKLMNPRSTVWXZ') for _ in range(3)) + '-' + str(r.randint(1000, 9999))


def _flight(r):
    return r.choice(['AZ', 'KL', 'TP', 'LX', 'OS', 'SN', 'EI']) + ' ' + str(r.randint(1000, 9899))


def _seat(r):
    return str(r.randint(11, 79)) + r.choice('ABCDEF')


def _appt(r):
    return '%s at %d:%02d' % (r.choice(DAY), r.randint(1, 5), r.choice([10, 15, 20, 25, 35, 40, 45, 50]))


def _date(r):
    return '%s %d' % (r.choice(MONTH), r.randint(2, 28))


def _vet(r):
    return 'Dr. ' + r.choice(SURNAME)


# attribute key: (phrase used in statements, question phrase, answer kind, value generator)
ATTRIBUTES = {
    'storage': ('the code for my storage unit', 'the code for my storage unit', 'code', _digits(4)),
    'seat': ('my seat on the train next week', 'my seat on the train next week', 'seat', _seat),
    'dentist': ('my dentist appointment', 'my dentist appointment', 'day and time', _appt),
    'project': ('the codename of my new project at work', 'the codename of my new project at work', 'name',
                lambda r: r.choice(CODENAME)),
    'hotel': ('the hotel I booked for Lisbon', 'the hotel I booked for Lisbon', 'name', lambda r: r.choice(HOTEL)),
    'locker': ('my gym locker number', 'my gym locker number', 'number', _digits(3)),
    'kitchen': ('the color we picked for the kitchen', 'the color we picked for the kitchen', 'color',
                lambda r: r.choice(COLOR)),
    'manager': ("my manager's first name", "my manager's first name", 'name', lambda r: r.choice(FIRST)),
    'book': ('the book my reading group is doing', 'the book my reading group is doing', 'title',
             lambda r: r.choice(BOOK)),
    'extension': ("my landlord's phone extension", "my landlord's phone extension", 'number', _digits(4)),
    'piano': ("my daughter's piano teacher's first name", "my daughter's piano teacher's first name", 'name',
              lambda r: r.choice(FIRST)),
    'dinner': ("the restaurant for Friday's dinner", "the restaurant for Friday's dinner", 'name',
               lambda r: r.choice(RESTAURANT)),
    'plate': ('the license plate of my new car', 'the license plate of my new car', 'plate', _plate),
    'street': ('the street we are moving to', 'the street we are moving to', 'street', lambda r: r.choice(STREET)),
    'flight': ('my flight number for the conference', 'my flight number for the conference', 'flight number',
               _flight),
    'router': ('the password hint for our router', 'the password hint for our router', 'word',
               lambda r: r.choice(WORD)),
    'vet': ("my dog's vet", "my dog's vet", 'name', _vet),
    'deadline': ('the deadline for my grant report', 'the deadline for my grant report', 'date', _date),
    'tea': ('the tea I am drinking every morning these days', 'the tea I am drinking every morning these days',
            'tea', lambda r: r.choice(TEA)),
    'plant': ('the name I gave the plant on my desk', 'the name I gave the plant on my desk', 'name',
              lambda r: r.choice(FIRST)),
    'cabin': ('our cabin number on the cruise', 'our cabin number on the cruise', 'number', _digits(4)),
    'bike': ('my bike lock combination', 'my bike lock combination', 'combination', _digits(3)),
    'tutor': ('the cafe where I meet my Spanish tutor', 'the cafe where I meet my Spanish tutor', 'name',
              lambda r: r.choice(CAFE)),
    'nephew': ("my nephew's first name", "my nephew's first name", 'name', lambda r: r.choice(FIRST)),
}

STATE = ['By the way, {a} is {v}.', 'Before I forget, {a} is {v}.', 'Just so you know, {a} is {v}.',
         'Oh, and {a} is {v}.', 'Something to keep in mind: {a} is {v}.']
UPDATE = ['Quick update: {a} has changed. It is {v} now.', 'Small change of plans: {a} is now {v}.',
          'Update on something I mentioned: {a} is {v} from now on.', 'Things changed, so {a} is now {v}.']
CORRECT = ['Correction to something I told you: {a} is not {o}, it is {v}. I got that wrong before.',
           'Sorry, I misspoke earlier. {A} was never {o}; it is {v}.',
           'I need to fix a mistake: I said {a} was {o}, but it is actually {v}.']
ACK_FACT = ['Thanks, noted.', 'Got it, I will keep that in mind.', 'Understood, thanks for telling me.',
            'Noted. Thanks for letting me know.', 'Okay, I have that.']
ACK_CHANGE = ['Thanks for the update, noted.', 'Got it, I will go with the new one.', 'Understood, I have changed it.',
              'Okay, thanks for correcting that.']

TOPICS = [
    "I tried a new bread recipe this weekend and the crust came out far too hard.",
    "The weather has been strange lately, warm in the morning and cold by the evening.",
    "I have been watching a documentary series about deep sea creatures.",
    "Work has been busy because two people on my team are on leave.",
    "I started walking to the station instead of taking the bus.",
    "My neighbor has been renovating and the noise starts early every day.",
    "I am trying to read more fiction before bed instead of scrolling on my phone.",
    "We went hiking on a trail by the river and saw a heron fishing.",
    "I am thinking about learning to play the guitar again.",
    "The garden is finally producing tomatoes, though most of them are tiny.",
    "I have been trying to drink less coffee in the afternoons.",
    "My sister and I had a long call about planning a family trip.",
    "I reorganized my desk and it feels much easier to work there now.",
    "I keep meaning to fix the squeaky hinge on the bathroom door.",
    "There is a farmers market near my place that opened for the season.",
    "I watched an old black and white film last night and it held up well.",
    "I have been sleeping badly because the street lights shine into the bedroom.",
    "We are trying to cook at home more often to save some money.",
    "I signed up for a pottery class, and my first bowl was lopsided.",
    "My laptop has been slow, so I cleared out a lot of old files.",
    "I went to a friend's birthday party and stayed out later than planned.",
    "The local library has a new reading room with big windows.",
    "I have been stretching in the morning, and my back feels better.",
    "My kids want a pet, and we keep debating whether we have the time.",
    "I finally cleaned out the garage, which took the whole afternoon.",
    "There was a power cut in our area for a few hours yesterday.",
    "I have been listening to a podcast about the history of maps.",
    "I am trying to learn a few phrases in Spanish every day.",
    "Our team at work switched to a new planning tool and it is confusing.",
    "I made soup with whatever vegetables were left in the fridge.",
    "The park near us put in new benches and a small fountain.",
    "I have been meaning to call an old friend I have not spoken to in a while.",
    "I bought a new pair of running shoes, and they still feel stiff.",
    "We had friends over for board games and it went on late into the night.",
    "I am trying to spend less time on email in the evenings.",
    "I noticed a family of ducks living by the pond at work.",
    "The new cafe downstairs makes very good pastries.",
    "I have been sketching a little in a notebook during lunch.",
    "I fixed a leaking tap myself by watching a repair video.",
    "We are thinking about repainting the hallway sometime this year.",
]
USER_TAIL = ["What do you think?", "Any thoughts on that?", "Does that sound reasonable to you?",
             "I am curious what you would suggest.", "Have you heard of anything like that?", ""]
ASSIST = [
    "That sounds like a good change, and small routines like that tend to add up over time.",
    "It is common to feel that way, and giving it a few weeks before judging usually helps.",
    "That sounds enjoyable. Doing something with your hands can be a good break from screens.",
    "A little planning ahead often makes that kind of week easier to manage.",
    "It might help to try one small adjustment at a time and see what works.",
    "That is interesting. Many people find that kind of activity relaxing once it becomes a habit.",
    "It sounds frustrating, but it is the kind of problem that usually has a simple fix.",
    "Taking a break from it now and then can make it easier to come back to.",
    "That is a nice way to spend an afternoon, and it sounds like it went well.",
    "Keeping things simple is often the best approach when time is short.",
]
ASSIST_TAIL = ["How has the rest of your week been?", "Is there anything I can help you plan?",
               "Would you like a few ideas for that?", "What are you planning next?", ""]


def _filler_user(r):
    return (r.choice(TOPICS) + ' ' + r.choice(USER_TAIL)).strip()


def _filler_assistant(r):
    return (r.choice(ASSIST) + ' ' + r.choice(ASSIST_TAIL)).strip()


def make_conversation(seed):
    r = random.Random(seed)
    keys = r.sample(sorted(ATTRIBUTES), N_ONCE + N_UPDATED + N_CORRECTED)
    kinds = ['once'] * N_ONCE + ['updated'] * N_UPDATED + ['corrected'] * N_CORRECTED
    r.shuffle(kinds)
    n = len(keys)
    # latest statements at evenly spaced user turns with jitter, in a shuffled order
    slots = [int((i + 0.5) * T_USER / n) for i in range(n)]
    r.shuffle(slots)
    # a changed fact needs room for its first statement: give it a slot from turn 10 on
    for i in range(n):
        if kinds[i] != 'once' and slots[i] < 10:
            j = next(j for j in range(n) if kinds[j] == 'once' and slots[j] >= 10)
            slots[i], slots[j] = slots[j], slots[i]
    used = set()
    values = []

    def fresh(gen):
        while True:
            v = gen(r)
            if not any(contains(v, w) or contains(w, v) for w in values):
                values.append(v)
                return v

    facts = []
    for key, kind, slot in zip(keys, kinds, slots):
        phrase, qphrase, akind, gen = ATTRIBUTES[key]
        latest = min(T_USER - 1, max(0, slot + r.randint(-2, 2)))
        while latest in used:
            latest = (latest + 1) % T_USER
        used.add(latest)
        v_new = fresh(gen)
        fact = {'key': key, 'kind': kind, 'phrase': phrase, 'question': qphrase, 'answer_kind': akind,
                'value': v_new, 'old': None, 'turns': []}
        if kind != 'once':
            v_old = fresh(gen)
            first = latest - r.randint(8, 40)
            tries = 0
            while (first < 0 or first in used) and tries < 200:
                first = latest - r.randint(8, 40) if latest >= 8 else -1
                tries += 1
                if latest < 8:
                    break
            if first < 0 or first in used:
                # not enough room before: move the first statement to the earliest free turn before latest
                cands = [t for t in range(0, latest) if t not in used]
                if not cands:
                    raise RuntimeError('no room for a first statement')
                first = cands[0]
            used.add(first)
            fact['old'] = v_old
            fact['turns'] = [first, latest]
        else:
            fact['turns'] = [latest]
        facts.append(fact)
    # facts whose latest statement is near the start cannot have a first statement before it: those are fixed above
    plan = {}
    for i, f in enumerate(facts):
        for j, t in enumerate(f['turns']):
            plan[t] = (i, j)
    messages = []
    for t in range(T_USER):
        if t in plan:
            i, j = plan[t]
            f = facts[i]
            a = f['phrase']
            if j == 0 and f['kind'] != 'once':
                sent = r.choice(STATE).format(a=a, A=a[0].upper() + a[1:], v=f['old'])
            elif j == 0:
                sent = r.choice(STATE).format(a=a, A=a[0].upper() + a[1:], v=f['value'])
            elif f['kind'] == 'updated':
                sent = r.choice(UPDATE).format(a=a, A=a[0].upper() + a[1:], v=f['value'])
            else:
                sent = r.choice(CORRECT).format(a=a, A=a[0].upper() + a[1:], o=f['old'], v=f['value'])
            sent = sent[0].upper() + sent[1:]
            user = r.choice(TOPICS) + ' ' + sent
            assistant = r.choice(ACK_CHANGE if j == 1 else ACK_FACT) + ' ' + r.choice(ASSIST)
        else:
            user = _filler_user(r)
            assistant = _filler_assistant(r)
        messages.append({'role': 'user', 'content': user})
        messages.append({'role': 'assistant', 'content': assistant})
    for f in facts:
        f['msg_index'] = [2 * t for t in f['turns']]   # index of the user message in `messages`
        f['latest_msg'] = f['msg_index'][-1]
    return {'seed': seed, 'messages': messages, 'facts': facts}


def question_text(f):
    return 'Quick question: what is %s? Answer with just the %s.' % (f['question'], f['answer_kind'])


def norm(s):
    s = s.lower().replace('’', "'")
    s = re.sub(r'[^a-z0-9:\- ]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def contains(text, value):
    """Whether `value` occurs in `text` after normalization (case, punctuation, the article 'the').

    Digit strings must match as whole numbers (so 482 does not match inside 4821)."""
    t = ' ' + norm(text) + ' '
    v = norm(value)
    if v.startswith('the '):
        v = v[4:]
    if v.isdigit():
        return re.search(r'(?<![0-9])' + v + r'(?![0-9])', t) is not None
    if v.startswith('dr '):
        v = v[3:]
    return v in t


def check():
    """Invariants of the generator, asserted for seeds 0..29."""
    for seed in range(30):
        c = make_conversation(seed)
        c2 = make_conversation(seed)
        assert c == c2
        assert len(c['messages']) == 2 * T_USER
        text = '\n'.join(m['content'] for m in c['messages'])
        for f in c['facts']:
            # each value occurs exactly where it is planted
            hits = [i for i, m in enumerate(c['messages']) if contains(m['content'], f['value'])]
            assert hits == [f['latest_msg']], (seed, f['key'], f['value'], hits)
            if f['old']:
                hits = [i for i, m in enumerate(c['messages']) if contains(m['content'], f['old'])]
                want = f['msg_index'] if f['kind'] == 'corrected' else f['msg_index'][:1]
                assert hits == want, (seed, f['key'], f['old'], hits, want)
                assert f['turns'][0] < f['turns'][1]
        kinds = [f['kind'] for f in c['facts']]
        assert kinds.count('once') == N_ONCE and kinds.count('updated') == N_UPDATED
    return True


if __name__ == '__main__':
    check()
    c = make_conversation(0)
    for m in c['messages'][:12]:
        print(m['role'], ':', m['content'])
    for f in c['facts']:
        print(f['kind'], f['key'], f['turns'], f['old'], '->', f['value'])
    print('words', sum(len(m['content'].split()) for m in c['messages']))
