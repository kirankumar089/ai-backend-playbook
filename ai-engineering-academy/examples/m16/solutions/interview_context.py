from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apps.history_service import fit_window, history_tokens

system = 'Support assistant.'
turns = [{'role': 'user', 'content': 'old ' * 20}, {'role': 'assistant', 'content': 'reply ' * 20}, {'role': 'user', 'content': 'latest question'}]
kept, dropped = fit_window(system, turns, 10)
assert dropped == 1 and kept[-1]['content'] == 'latest question'
assert history_tokens(system, kept) <= 10
print('one old pair dropped; newest user request intact')
