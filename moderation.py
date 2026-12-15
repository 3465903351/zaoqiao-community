import re, unicodedata

def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKC', text).casefold() if not c.isspace() and unicodedata.category(c) != 'Cf')

def matches(text, words):
    value = normalize(text)
    found = [w for w in words if normalize(w) and normalize(w) in value]
    if re.search(r'(?<![A-Z0-9])[A-Z][12][0-9]{8}(?![0-9])', value.upper()):
        found.append('疑似身分證字號')
    if re.search(r'(?<!\d)09\d{2}-?\d{3}-?\d{3}(?!\d)', value):
        found.append('疑似手機號碼')
    return found
