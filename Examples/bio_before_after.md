- Voor: oorspronkelijke bio en opdracht van 80–120 woorden.
- Feedback: herhaling, generieke opening, ongevraagde bookingdoelen en aangenomen gender.
- Aanpassing: nieuwe promptregels én een kortere opdracht.
- Na: de nieuwe bio.
- Jullie oordeel: compacter, natuurlijker en meer gericht op de muziek.
Zeg erbij:
We verbeterden zowel de template als de lengte-instructie. Dit voorbeeld toont onze iteratie en menselijke review; het is geen gecontroleerde vergelijking van alleen de template.



BEfore:


BIO:
Luna Vale is an Amsterdam-based DJ working across Afro house and melodic house. Her sets pair warm percussion with gradual builds and melodic transitions, giving rhythm and melody room to develop. The emphasis is on percussion, patient progression and clear melodic movement. Based in the Netherlands, Luna is looking to connect with clubs and event programmers seeking Afro and melodic house for their programmes.

REVIEW NOTES:
Source: brand-luna-001. The profile identifies Luna Vale as a fictional coursework example, not a real artist.
(.venv) PS C:\Users\alang\Documents\GitHub\COurseIronhack\dj-content-studio> python -c "from pathli



AFTER:
rammers seeking Afro and melodic house for their programmes.

REVIEW NOTES:
Source: brand-luna-001. The profile identifies Luna Vale as a fictional coursework example, not a real artist.
(.venv) PS C:\Users\alang\Documents\GitHub\COurseIronhack\dj-content-studio> python -c "from pathlib import Path; from src.llm_generator import generate_content; brand = Path('knowledge/brand/dj_profile.md').read_text(encoding='utf-8'); print(generate_content(brand, '', 'Write a concise English artist bio of around 40–60 words. Give it musical character, avoid repetition and leave out booking goals.', content_format='bio'))"
BIO:
Warm percussion sets the pulse in Luna Vale’s Afro and melodic house sets, as gradual builds open into flowing melodic transitions. Based in Amsterdam, Luna balances rhythmic drive with space for the melody to breathe.

REVIEW NOTES:
Source: brand-luna-001. The profile identifies Luna Vale as a fictional coursework example.
(.venv) PS C:\Users\alang\Documents\GitHub\COurseIronhack\dj-content-studio> git add -- prompts/artist_bio.md
>> git commit -m "Improve bio voice and avoid repetition and assumed pronouns"
>> git push