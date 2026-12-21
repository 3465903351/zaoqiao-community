"""Original symbolic music: a tiny transition model + arrangement rules.
No external corpus, API, vocal synthesis or claim of Hakka music authenticity.
"""
import random
import hashlib
from collections import Counter, defaultdict

STYLES = {
    'nursery': '童謠', 'folk': '民謠（五聲音階）', 'pop': '流行',
    'instrumental': '輕音樂', 'ballad': '抒情'
}
MOODS = {'bright':'輕快','warm':'溫暖','nostalgic':'懷舊','lively':'活潑','calm':'寧靜','moving':'感動'}
INSTRUMENTS = {'piano':'鋼琴音色','guitar':'吉他音色','flute':'長笛音色','ukulele':'烏克麗麗音色','strings':'弦樂音色'}
# Authored abstract scale-degree phrases; not transcriptions of existing songs.
PHRASES = {
 'nursery': [(0,1,2,1,0,2,4,2,1,0),(2,2,4,5,4,2,1,0),(0,0,2,3,2,1,0)],
 'folk': [(0,1,2,4,2,1,0),(2,4,5,4,2,1,2,0),(0,2,1,4,5,4,2,0)],
 'pop': [(0,2,4,4,5,4,2,1,0),(4,5,4,2,3,2,1,0),(0,2,3,4,6,5,4,2)],
 'instrumental': [(0,2,4,6,5,4,2,0),(1,3,4,2,0,1,2,4),(4,3,2,1,2,0)],
 'ballad': [(0,2,3,4,5,4,3,2,1,0),(2,4,5,6,5,4,2,1),(4,2,3,4,2,0)],
}
CHORDS = {
    'nursery':[0,3,4,0], 'folk':[0,3,0,4], 'pop':[0,4,5,3],
    'instrumental':[0,5,3,4], 'ballad':[0,5,3,4]
}
RHYTHMS = {
    'nursery':[(1,1,1,1),(1,0.5,0.5,2),(2,1,1)],
    'folk':[(1,1,2),(0.5,0.5,1,2),(2,1,0.5,0.5)],
    'pop':[(0.5,0.5,1,1,1),(1,1,0.5,0.5,1),(1.5,0.5,1,1)],
    'instrumental':[(2,2),(1,1.5,0.5,1),(1,1,2)],
    'ballad':[(2,1,1),(1.5,0.5,2),(1,1,2)]
}

def compose(settings):
    """Returns JSON-safe events with beats, MIDI pitches, velocities, track names."""
    style, mood, bpm = (settings[k] for k in ('style','mood','bpm'))
    rng = random.Random(int.from_bytes(hashlib.sha256(
        (str(settings['seed'])+'|'+settings['title']+'|'+settings['keywords']+'|'+style+'|'+mood).encode()).digest()[:8], 'big'))
    minor = mood in ('nostalgic','moving')
    root = 57 if minor else 60
    scale = [0,2,3,5,7,8,10] if minor else [0,2,4,5,7,9,11]
    degrees = [0,1,2,4,6 if minor else 5] if style=='folk' else list(range(7))
    if style=='folk' and minor:
        degrees = [0,2,3,4,6]  # minor pentatonic
    model = defaultdict(Counter)
    for phrase in PHRASES[style]:
        for a,b in zip(phrase,phrase[1:]):
            model[a][b]+=1
    bars = max(4, round(settings['duration']*bpm/240))
    beats = bars*4
    events=[]; chords=[]; melody=[]; prev=0
    insts = settings['instruments']
    names=['C','C♯','D','E♭','E','F','F♯','G','A♭','A','B♭','B']
    def pitch(degree,octave=0):
        return root + scale[degree%7] + 12*(degree//7+octave)
    def event(start,length,note,vel,inst):
        events.append([round(start,3),round(length,3),note,vel,inst])
    for bar in range(bars):
        chord = 0 if bar==bars-1 else CHORDS[style][bar%4]
        triad = [chord,chord+2,chord+4]
        intervals = [pitch(d)-pitch(chord) for d in triad]
        chords.append(names[pitch(chord)%12]+('m' if intervals[1]==3 else ''))
        rhythm = (2,2) if bar==bars-1 else rng.choice(RHYTHMS[style])
        pos=bar*4
        for i,length in enumerate(rhythm):
            choices = degrees
            weights = [(2 + 6*model[prev][d]) * (2.7 if d%7 in [x%7 for x in triad] and i==0 else 1) *
                       (1.4 if abs(d-prev)<=2 else .35) for d in choices]
            d=0 if bar==bars-1 and i==len(rhythm)-1 else rng.choices(choices,weights)[0]
            prev=d
            note=pitch(d)
            event(pos,length*.90,note,84 if mood in ('bright','lively') else 72,insts[0])
            melody.append([pos,note])
            pos+=length
        # Bass and harmonic comping use selected instruments; with one instrument
        # the same voice plays lower pitches instead of silently adding another.
        comp=insts[1] if len(insts)>1 else insts[0]
        event(bar*4,1.8,pitch(chord,-2),48,comp)
        event(bar*4+2,1.8,pitch(chord+4,-2),44,comp)
        if style in ('pop','nursery'):
            for beat in (0,2):
                for d in triad:
                    event(bar*4+beat,0.8,pitch(d,-1),43,comp)
        else:
            for j,d in enumerate(triad+[triad[1]]):
                event(bar*4+j,0.87,pitch(d,-1),43,comp)
        for k,inst in enumerate(insts[2:]):
            event(bar*4,3.5,pitch(triad[k%3],-1 if k==0 else 0),37,inst)
        if settings['percussion']:
            for beat in range(4):
                event(bar*4+beat,.14,36 if beat%2==0 else 38,49,'drums')
    return dict(bpm=bpm,beats=beats,seconds=round(beats*60/bpm,2),bars=bars,key=('A 小調' if minor else 'C 大調'),
        chords=chords,melody=melody,events=sorted(events,key=lambda x:x[0]),seed=settings['seed'])

def lyrics(settings):
    """Editable Mandarin writing prompts, not a translation model."""
    words=[w.strip()[:24] for w in settings['keywords'].replace('、',',').replace('，',',').split(',') if w.strip()][:4]
    theme=settings['title']
    a=words[0] if words else theme
    b=words[1] if len(words)>1 else '家鄉的風'
    c=words[2] if len(words)>2 else '笑容'
    lines = {
        'bright':('迎著晨光出發','把快樂唱給你聽'),
        'warm':('把回憶放進心裡','一路有你真好'),
        'nostalgic':('沿著記憶的小路','把從前輕輕唱起'),
        'lively':('拍拍雙手向前走','跟著節拍一起唱'),
        'calm':('慢慢聽見風的聲音','讓心安靜下來'),
        'moving':('把想念寫進歌裡','讓溫柔陪我前行'),
    }[settings['mood']]
    if settings['style']=='nursery':
        opening=f'{a}，{a}，一起來\n{b}，{b}，慢慢看'
    else:
        opening=f'在{a}的故事裡\n我想起{b}的模樣'
    return f'【主歌】\n{opening}\n{lines[0]}\n記住這一刻的{c}\n\n【副歌】\n{theme}，我把它唱成歌\n{lines[1]}\n{theme}，我把它唱成歌\n讓家鄉的故事繼續走'
