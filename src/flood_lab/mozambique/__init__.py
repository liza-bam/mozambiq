"""Mozambique flood study (docs/flood/mozambique_requirements.md): logic without crc-sdk."""

#: the three observed floods at Chókwè the study is tested against, as the requirements name them
#: (section 1: "February 2000, January 2013 and January 2026"); tests/flood/test_mozambique_page.py
#: checks this list against that sentence
CHOKWE_EVENT_YEARS = (2000, 2013, 2026)
#: the same floods with their months, as that sentence names them (the story's event chips)
CHOKWE_EVENTS = (("February", 2000), ("January", 2013), ("January", 2026))
