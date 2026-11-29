"""Auto-director: turns a PLAIN narration script (no tags) into shots - locations, characters, expressions, actions, cameras.
Rule-based and multilingual (tr, en, es, fr, ar). The word order of the script is never changed."""
import re, hashlib
from story import fold

SENT_END = re.compile(r'[.!?…]+["\')\]]*$')
SOFT_END = re.compile(r'[,;:—–]+["\')\]]*$')
CONJ = set(fold(w) for w in 'and but so then while when because until as or y pero entonces mientras cuando porque hasta como o et mais alors pendant quand parce que jusqu ou ve ama sonra iken cunku kadar veya ta lakin ثم لكن و بينما عندما لان حتى'.split())

STOP = {
 'en': set('the a an and of to in on at is was were it he she they we you i my me his her their our this that with for from by as be been are not no yes so but or if then when what who how why do did does had has have'.split()),
 'tr': set('ve bir bu su o ile icin ama ben sen biz siz onlar de da mi ne ki gibi cok daha en her hic'.split()),
 'es': set('el la los las un una y de que en es por con para su sus mi mis se lo al del pero como mas'.split()),
 'fr': set('le la les un une et de des du que qui en est pour avec sur dans mon ma mes son sa ses pas il elle ils nous vous je tu mais comme'.split()),
}

def detect_lang(text):
    if re.search('[\u0600-\u06ff]', text): return 'ar'
    toks = [fold(t) for t in re.findall(r"[^\W\d_]+", text.lower())]
    score = {k: sum(1 for t in toks if t in v) for k, v in STOP.items()}
    if re.search('[ğışİ]', text): score['tr'] += 6
    if re.search('[ñ¿¡]', text): score['es'] += 6
    if re.search('[àâêèîôûœç]', text): score['fr'] += 2
    return max(score, key=score.get)

def clean_script(text):
    t = re.sub(r'\[[^\]]*\]', ' ', text)                       # [music] and similar tags
    t = re.sub(r'(?m)^\s*(LANG|CAPTIONS?|TITLE|DESCRIPTION|BAŞLIK|ACIKLAMA|AÇIKLAMA)\s*:.*$', ' ', t, flags=re.I)
    t = re.sub(r'(?m)^\s*\d{1,3}\s*[.:)]\s+', ' ', t)           # numbering at line start
    t = re.sub(r'[*_#`>]+', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()

def chunk_words(tokens):
    """Split the token list into shots of ~3-7 words, preferably at sentence ends, commas and conjunctions."""
    chunks = []; cur = []
    for i, tok in enumerate(tokens):
        cur.append(tok)
        n = len(cur); nxt = tokens[i + 1] if i + 1 < len(tokens) else None
        if SENT_END.search(tok) and n >= 3: chunks.append(cur); cur = []; continue
        if SOFT_END.search(tok) and n >= 4: chunks.append(cur); cur = []; continue
        if n >= 5 and nxt is not None and fold(nxt) in CONJ: chunks.append(cur); cur = []; continue
        if n >= 8: chunks.append(cur); cur = []
    if cur:
        if chunks and len(cur) < 3: chunks[-1] += cur
        else: chunks.append(cur)
    return chunks

# ---------------- lexicons (folded words / stems) ----------------
def L(s): return [fold(x) for x in s.split()]
LOCATIONS = [
 ('basement', L('basement cellar attic bodrum çatı sotano sótano ático sous-sol cave قبو')),
 ('underwater', L('underwater ocean reef fish okyanus balık bajo-el-agua océano oceano pez sous-leau poisson تحت-الماء المحيط سمك')),
 ('classroom', L('school classroom teacher recess homework okul sınıf sinif öğretmen ogretmen ders escuela colegio clase maestra maestro profesor école ecole classe professeur مدرسة صف معلم معلمة')),
 ('kitchen', L('kitchen fridge stove mutfak cocina cocinar cuisine cuisiner مطبخ')),
 ('bedroom', L('bedroom bed pajamas pyjamas sleep slept asleep yatak yatağ uyku uyu oda dormitorio cama pijama dormir chambre lit pyjama غرفة سرير نام')),
 ('living_room', L('living couch sofa tv salon sala koltuk oturma salón salon canapé canape صالة أريكة')),
 ('office', L('office boss work meeting ofis patron toplantı oficina jefe reunión bureau patron réunion مكتب')),
 ('shop', L('shop store market bakery supermarket mağaza magaza dükkan dukkan fırın firin market tienda panadería mercado magasin boulangerie boutique متجر محل مخبز سوق')),
 ('beach', L('beach sea sand plaj sahil deniz kum playa mar arena plage mer sable شاطئ بحر رمل')),
 ('mountain', L('mountain hill cliff moon dağ dag tepe uçurum ay montaña montana colina luna montagne colline lune جبل تل قمر')),
 ('forest', L('forest woods jungle orman ormanda bosque selva forêt foret غابة')),
 ('park', L('park playground lake pond duck göl gol bahçe bahce parque lago parc lac حديقة بحيرة')),
 ('city', L('city downtown skyscraper skyscrapers building şehir sehir gökdelen gokdelen bina ciudad rascacielos edificio ville gratte-ciel immeuble مدينة ناطحة')),
 ('house', L('house yard garden roof porch ev bahçe bahce çatı casa jardín jardin maison toit بيت منزل حديقة')),
 ('street', L('town street road neighborhood village sidewalk kasaba sokak cadde mahalle köy koy calle pueblo barrio rue village quartier شارع بلدة قرية حي')),
]
LOC_ALIAS_TOD = {'mountain': None}
NIGHT = L('night midnight dark moon bedtime stars gece karanlık karanlik ay yıldız noche medianoche oscuro luna nuit minuit obscurité lune ليل منتصف-الليل ظلام')
DAWN = L('morning sunrise breakfast sabah kahvaltı mañana manana desayuno matin lever-de-soleil petit-déjeuner صباح')
DUSK = L('evening sunset dusk akşam aksam gün-batımı tarde atardecer soir crépuscule مساء غروب')
DAYW = L('afternoon noon lunch öğle ogle öğlen mediodía almuerzo midi déjeuner ظهر غداء')

EXPR = [
 ('shocked', 'shocked impossible gasped gasp şok soc choc صدم'),
 ('scared', 'scared afraid fear terrified scream screamed screaming monster ghost korktu korku korkunç bağır bagir bağırdı canavar hayalet miedo asustado grito gritó monstruo fantasma peur effrayé cri monstre fantôme خوف خائف صرخ وحش شبح'),
 ('cry', 'cry cried crying tears sobbed ağla agla ağladı gözyaşı lloró llorar lágrimas pleur larmes pleuré بكى بكاء دموع'),
 ('laugh', 'laugh laughed laughing giggled haha güldü gül kahkaha rió reír risa rire rit ضحك'),
 ('angry', 'angry mad furious yelled shouted kızdı kızgın sinir bağırdı enojado furioso gritó colère fâché furieux غضب غاضب'),
 ('surprised', 'suddenly surprise surprised wow gasp birden aniden şaşırdı şaşk de-repente sorpresa sorprendido soudain surpris فجأة مفاجأة'),
 ('worried', 'worried nervous anxious careful endişe tedirgin preocupado nervioso inquiet nerveux قلق'),
 ('sad', 'sad lonely sorry lost miss üzgün üzüldü yalnız triste solo perdido déçu seul perdu حزين وحيد'),
 ('love', 'love loved hugged kiss sevgi sarıldı sevdi amor abrazó beso amour embrassé حب عانق'),
 ('excited', 'excited amazing awesome yay hooray win won heyecan harika kazandı emocionado increíble genial ganó excité génial gagné متحمس رائع فاز'),
 ('happy', 'happy smiled smile joy fun great glad mutlu güldü gülümsedi sevinç eğlence feliz sonrió alegría divertido heureux sourit joie سعيد ابتسم فرح'),
 ('thinking', 'wonder wondered think thought idea realized düşündü fikir fark pensó idea notó pensé idée remarqué فكر فكرة'),
 ('sleepy', 'tired sleepy yawn exhausted yorgun uykulu esne cansado sueño bostezó fatigué sommeil fatigue تعبان نعاس'),
 ('evil', 'evil villain trap sneaky kötü tuzak malvado trampa méchant piège شرير فخ'),
 ('embarrassed', 'embarrassed blushed utandı kızardı avergonzado sonrojó gêné rougit خجل'),
 ('serious', 'serious rule rules law banned forbidden ciddi kural yasak kanun serio regla ley prohibido sérieux règle loi interdit جاد قاعدة ممنوع'),
]
EXPR = [(k, L(v)) for k, v in EXPR]

ACTIONS = [
 ('run', 'ran run running runs raced rushed koştu koş koşuyor corrió correr corrí courut courir couru ركض'),
 ('walk', 'walk walked walking walks strolled yürüdü yürü yürüyor caminó caminar marcha marché marcher مشى'),
 ('jump', 'jump jumped jumping leaped climbed atladı atla zıpla saltó saltar sauté sauter قفز'),
 ('fall', 'fell fall falling dropped tripped düştü düş cayó caer cayó tomba tomber سقط'),
 ('hide', 'hide hid hiding sneaked saklandı sakla escondió esconder cacha caché cacher اختبأ'),
 ('point', 'point pointed pointing işaret señaló señalar pointa montra أشار'),
 ('look', 'look looked saw watch watched stared baktı bak izledi gördü miró vio mirar regarda vu regarder نظر شاهد'),
 ('hug', 'hug hugged embrace sarıldı sarıl abrazó abrazar serra étreint عانق'),
 ('dance', 'dance danced dancing dans etti bailó bailar dansa رقص'),
 ('eat', 'ate eat eating drank yedi yiyor içti comió comer bebió mangé manger bu أكل شرب'),
 ('sleep', 'slept sleep asleep uyudu uyu dormió dormir dormi dormir نام'),
 ('knock', 'knock knocked kapıyı-çaldı tok toc golpeó frappa toqué طرق'),
 ('type', 'typed typing computer bilgisayar computadora ordenador ordinateur كمبيوتر'),
 ('sit', 'sat sit sitting oturdu otur sentó sentarse assis assit جلس'),
 ('wave', 'waved wave waving el-salladı saludó saluer salua لوح'),
 ('celebrate', 'cheered celebrate won victory kazandı kutladı celebró ganó célébra gagné احتفل فاز'),
 ('shock', 'screamed shouted yelled bağırdı çığlık gritó gritar cria hurla صرخ'),
 ('think', 'wondered thought think düşündü pensó pensé فكر'),
]
ACTIONS = [(k, L(v)) for k, v in ACTIONS]

ROLES = {  # role key -> (folded words, spec)
 'mom': (L('mom mother mama mommy anne annem mamá madre mamá mère maman أمي أم ماما'), dict(body='woman', skin='peach', hair='bun', hair_color='brown', top='red', outfit='apron', bottom='navy')),
 'dad': (L('dad father papa daddy baba babam padre papá père أبي أب بابا'), dict(body='man', skin='tan', hair='short', hair_color='black', top='green', outfit='jacket', top2='white', bottom='jeans', acc='mustache')),
 'grandma': (L('grandma grandmother granny nene büyükanne büyükannem babaanne babaannem anneanne abuela grand-mère mamie جدتي جدة'), dict(body='granny', skin='pale', hair='bun', hair_color='white', top='purple', pattern='knit', outfit='dress', bottom='purple', acc='glasses')),
 'grandpa': (L('grandpa grandfather dede dedem büyükbaba abuelo grand-père papi جدي جد'), dict(body='old', skin='pale', hair='short', hair_color='white', top='brown', pattern='knit', outfit='jacket', top2='cream', bottom='khaki', acc='glasses,mustache')),
 'teacher': (L('teacher öğretmen ogretmen hoca maestra maestro profesora profesor professeur enseignant معلم معلمة'), dict(body='woman', skin='light', hair='bun', hair_color='ginger', top='teal', outfit='jacket', top2='white', bottom='darkgrey', acc='glasses')),
 'sister': (L('sister kız-kardeş kız-kardeşim abla ablam hermana soeur sœur أختي'), dict(body='girl', skin='peach', hair='ponytail', hair_color='blonde', top='pink', outfit='tee', bottom='navy')),
 'brother': (L('brother erkek-kardeş abi abim kardeşim hermano frère أخي'), dict(body='boy', skin='peach', hair='messy', hair_color='ginger', top='orange', outfit='hoodie', bottom='jeans')),
 'friend': (L('friend buddy arkadaş arkadaşım arkadas amigo amiga ami amie صديقي صديق صديقتي'), dict(body='teen', skin='brown', hair='curly', hair_color='black', top='yellow', pattern='stripes', top2='white', outfit='tee', bottom='khaki')),
 'baby': (L('baby bebek bebé bebe bébé طفل رضيع'), dict(body='baby', skin='light', hair='bald', top='lightblue', outfit='tee', bottom='lightblue')),
 'mayor': (L('mayor belediye-başkanı alcalde maire عمدة'), dict(body='man', skin='tan', hair='bald', top='black', outfit='suit', top2='white', bottom='black', acc='mustache,tie')),
 'doctor': (L('doctor doktor médico doctor médecin طبيب'), dict(body='woman', skin='tan', hair='ponytail', hair_color='black', top='white', outfit='tee', bottom='teal', acc='labcoat,glasses')),
}
FIRST_PERSON = set(L('i my me myself im ive id we our us ben benim bana beni bizim biz yo mi mí nuestro nosotros je moi mon ma mes nous notre أنا لي'))
NAME_CUES = [r"\b(?i:my name is|my name's) ([A-Z][\w'’-]+)", r"\b(?i:i['’]?m|i am) ([A-Z][\w'’-]+)", r"\b(?i:adım|adim|ismim) ([A-ZÇĞİÖŞÜ][\w'’-]+)", r"\b(?:Ben|ben) ([A-ZÇĞİÖŞÜ][\w'’-]+)",
             r"\b(?i:me llamo|mi nombre es|soy) ([A-ZÁÉÍÓÚÑ][\w'’-]+)", r"\b(?i:je m['’]appelle|mon nom est|je suis) ([A-ZÀ-Ý][\w'’-]+)", r"اسمي (\S+)"]
SKIN = ['peach', 'tan', 'brown', 'light', 'dark']; HAIRS = ['short', 'messy', 'spiky', 'curly', 'long', 'ponytail', 'bob']
HAIRC = ['brown', 'black', 'blonde', 'ginger', 'darkbrown']; TOPS = ['blue', 'red', 'green', 'orange', 'purple', 'teal', 'yellow', 'pink']

def _h(s): return int(hashlib.md5(s.encode()).hexdigest(), 16)

def name_spec(name, idx):
    h = _h(name)
    girl = name.lower().rstrip('’\'s')[-1:] in 'aeiy' and h % 2 == 0
    return dict(body='girl' if girl else 'boy' if h % 3 else 'teen', skin=SKIN[h % 5], hair='ponytail' if girl else HAIRS[h % 4], hair_color=HAIRC[(h >> 3) % 5],
                top=TOPS[(h >> 5) % 8], outfit=['tee', 'hoodie', 'jacket'][(h >> 7) % 3], top2='white', bottom=['jeans', 'navy', 'khaki'][(h >> 9) % 3],
                acc='glasses' if (h >> 11) % 5 == 0 else '')

def detect_cast(text, tokens, lang):
    low = {fold(t) for t in tokens}
    narr = 'Me'
    for pat in NAME_CUES:
        m = re.search(pat, text)
        if m: narr = re.sub(r"['’].*$", '', m.group(1)).strip('.,!?'); break
    counts = {}
    for t in tokens:
        w = re.sub(r"['’]\w+$", '', t.strip('.,!?;:"()'))
        if len(w) > 2 and w[0].isupper() and fold(w) not in low_lower(tokens) and fold(w) not in set(ALLSTOP):
            counts[w] = counts.get(w, 0) + 1
    names = [n for n, c in sorted(counts.items(), key=lambda x: -x[1]) if c >= 2 and n != narr][:3]
    cast = {narr: dict(name_spec(narr, 0), body='teen')}
    for i, n in enumerate(names): cast[n] = name_spec(n, i + 1)
    roles_found = {}
    for role, (words, spec) in ROLES.items():
        c = sum(1 for t in tokens if role_match(fold(t), words))
        if c >= 1: roles_found[role] = c
    for role in sorted(roles_found, key=lambda r: -roles_found[r])[:3]: cast[role.capitalize()] = dict(ROLES[role][1])
    return narr, cast

ALLSTOP = set().union(*STOP.values()) | set(L('i mr mrs ms dr monday tuesday wednesday thursday friday saturday sunday january february'))
_LOWER_CACHE = {}
def low_lower(tokens):
    k = id(tokens)
    if k not in _LOWER_CACHE: _LOWER_CACHE.clear(); _LOWER_CACHE[k] = {fold(t) for t in tokens if t[:1].islower()}
    return _LOWER_CACHE[k]

def role_match(w, words):
    for x in words:
        if w == x or (len(x) >= 4 and w.startswith(x) and len(w) <= len(x) + 4): return True
    return False

def kw_hit(w, words):
    for x in words:
        if w == x or (len(x) >= 5 and w.startswith(x) and len(w) <= len(x) + 4): return True
    return False

def direct(text, lang=None):
    clean = clean_script(text)
    lang = (lang or detect_lang(clean))[:2]
    tokens = clean.split()
    if not tokens: return dict(lang=lang, cast={}, shots=[])
    narr, cast = detect_cast(clean, tokens, lang)
    names = list(cast.keys())
    chunks = chunk_words(tokens)
    shots = []; loc = 'street'; tod = 'day'; prev_loc = None; last_focus = narr; i_cam = 0
    cyc = ['medium', 'closeup', 'wide', 'medium', 'low', 'closeup', 'over', 'medium', 'dutch', 'closeup']
    moves = ['push', 'pan', 'pull', 'orbit', 'handheld', 'push']
    for si, ch in enumerate(chunks):
        fw = [fold(re.sub(r"['’]\w*$", '', t.strip('.,!?;:"()'))) for t in ch]
        # location & time of day (last keyword in the chunk wins; persists)
        new_loc = None
        for w in fw:
            for name, words in LOCATIONS:
                if kw_hit(w, words): new_loc = name
        if new_loc: loc = new_loc
        for w in fw:
            if kw_hit(w, NIGHT): tod = 'night'
            elif kw_hit(w, DUSK): tod = 'dusk'
            elif kw_hit(w, DAWN): tod = 'day'
            elif kw_hit(w, DAYW): tod = 'day'
        # characters present
        present = []
        for t, w in zip(ch, fw):
            raw = re.sub(r"['’]\w*$", '', t.strip('.,!?;:"()'))
            for n in names:
                if raw == n or (n.lower() in ROLES and role_match(w, ROLES[n.lower()][0])):
                    if n not in present: present.append(n)
        if any(w in FIRST_PERSON for w in fw) and narr not in present: present.insert(0, narr)
        if not present: present = [last_focus] if last_focus in names else [narr]
        present = present[:3]; focus = present[0]; last_focus = focus
        # expression for the focus character, action
        expr = 'neutral'; act = 'talk' if si % 2 == 0 else 'idle'
        for w in fw:
            for k, words in EXPR:
                if kw_hit(w, words): expr = k; break
        last = ch[-1]
        if expr == 'neutral':
            if last.endswith('?'): expr = 'thinking'
            elif last.endswith('!'): expr = 'excited'
            elif si % 5 == 1: expr = 'happy'
        for w in fw:
            for k, words in ACTIONS:
                if kw_hit(w, words): act = k; break
        if act in ('walk', 'run') and si % 2: act = act + ''          # lateral movement shows the town
        chars = []
        for j, n in enumerate(present):
            chars.append(dict(name=n, expr=expr if j == 0 else ('worried' if expr in ('scared', 'shocked') else 'neutral'), exprs=[expr if j == 0 else 'neutral'],
                              action=act if j == 0 else 'listen', focus=(j == 0)))
        # camera
        if si == 0: cam = 'establish' if loc in ('street', 'city', 'park', 'house') else 'wide'
        elif loc != prev_loc and prev_loc is not None: cam = 'wide'
        elif expr in ('shocked', 'scared', 'cry', 'angry', 'love', 'surprised'): cam = 'closeup' if i_cam % 2 else 'extreme'
        else: cam = cyc[i_cam % len(cyc)]
        if cam == 'over' and len(chars) < 2: cam = 'medium'
        i_cam += 1; prev_loc = loc
        shots.append(dict(loc=loc, tod=tod, cam=cam, move=moves[si % len(moves)], chars=chars, props=[], narr=' '.join(ch)))
    return dict(lang=lang, cast=cast, shots=shots)

if __name__ == '__main__':
    import sys, json
    st = direct(open(sys.argv[1], encoding='utf-8').read())
    print(st['lang'], list(st['cast'].keys()), len(st['shots']), 'shots')
    for s in st['shots'][:int(sys.argv[2]) if len(sys.argv) > 2 else 25]:
        print(f"{s['loc']}@{s['tod']} | {s['cam']}/{s['move']} | " + ', '.join(f"{c['name']}={c['expr']}:{c['action']}" for c in s['chars']) + ' :: ' + s['narr'])
