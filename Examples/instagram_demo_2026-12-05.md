
(.venv) PS C:\Users\alang\Documents\GitHub\COurseIronhack\dj-content-studio> python -c "from pathlib import Path; from src.llm_generator import generate_content; brand = Path('knowledge/brand/dj_profile.md').read_text(encoding='utf-8'); event = Path('knowledge/events/luna_vale_amsterdam_2027-01-16.md').read_text(encoding='utf-8'); print(generate_content(brand, event, 'Write a short, natural English Instagram caption announcing this demo event. Include date, venue and city. Clearly label it as a fictional coursework example. Do not invent links or other performers.', content_format='instagram'))"
CAPTION:
Fictional coursework example: I’m playing Afterglow Sessions at Ember Room in Amsterdam on 16 January 2027. Expect warm percussion, gradual builds and melodic transitions.

REVIEW NOTES:
Sources: brand-luna-001, event-luna-001. The appearance is fictional and confirmed only within the coursework scenario.
(.venv) PS C:\Users\alang\Documents\GitHub\COurseIronhack\dj-content-studio> 