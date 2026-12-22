"""Was the real counterpart already on sale in the year the game is set? The limit is "sold_before" in rules.json (null: any year, but it must be recorded).
period = {introduced: year | 'before YEAR' | 'generic', source: page, manual date, catalog, patent or standard, note: how sure, or why it is timeless}"""
import json,os,re
from pathlib import Path
_f=Path(os.environ.get('REMASTER_RULES',Path(__file__).resolve().parents[1]/'rules.json'))
RULES=json.loads(_f.read_text(encoding='utf8')) if _f.is_file() else {}
LIMIT=RULES.get('sold_before')
def faults(c):
 "What is wrong with the age record of one counterpart."
 if not isinstance(c,dict) or not c:return ['Period: no record of when the real thing was first sold']
 y=str(c.get('introduced','')).strip().lower();why=str(c.get('note','')).strip();src=str(c.get('source','')).strip()
 if y=='generic':return [] if len(why)>=25 else ['Period: say why this form has not changed for decades']
 m=re.fullmatch(r'(before |by )?((?:18|19|20)\d\d)',y)
 if not m:return ['Period: give the year it was introduced, "before YEAR" or "generic"']
 if LIMIT and int(m[2])>LIMIT-(m[1]!='before '):return [f'Period: too new, {y} (must be on sale before {LIMIT})']
 return [] if len(src)>=8 else ['Period: no source for the year '+y]
