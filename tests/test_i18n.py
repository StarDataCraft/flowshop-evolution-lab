"""The lab page's Chinese, Japanese and German texts cover the same strings and keep every number slot."""
import json,re,pathlib
LAB=pathlib.Path(__file__).parents[1]/"lab"
def load():
    s=(LAB/"i18n.js").read_text(encoding="utf-8"); s=s[s.index("LAB_I18N=")+9:].rstrip().rstrip(";")
    return json.loads(re.sub(r"(?m)^(\{?)\n?(zh|ja|de):",r'\1"\2":',s))
def test_same_strings_and_slots():
    d=load(); assert set(d["zh"])==set(d["ja"])==set(d["de"])
    slots=lambda x:sorted(re.findall(r"\{\w+\}",x))
    for t in d.values():
        for k,v in t.items(): assert v.strip() and slots(k)==slots(v),k
def test_every_translated_call_has_an_entry():
    keys=load()["zh"]; page=(LAB/"index.html").read_text(encoding="utf-8")
    used=re.findall(r"\btr\('((?:[^'\\\\]|\\\\.)*)'",page); assert len(used)>40
    assert not [k for k in used if k.replace("\\n","\n") not in keys]
