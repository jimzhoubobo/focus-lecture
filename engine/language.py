"""Catch untranslated narration while allowing variables and short technical names."""
import re

def untranslated(text):
    if not isinstance(text,str) or not text.strip():
        return True
    words=re.findall(r'[A-Za-z]+',text)
    if not words:
        return False
    if re.search(r'[A-Za-z]{2,}[\s,，;:—-]+[A-Za-z]{2,}',text):
        return True
    chinese=re.search(r'[\u3400-\u9fff]',text)
    for word in words:
        if len(word)==1 or word in ('sin','cos','tan','log','ln','lim','exp','max','min','Re','Im'):
            continue
        if word.isupper() and len(word)<=5:
            continue
        if not chinese or (word.islower() and len(word)>=5):
            return True
    return False
