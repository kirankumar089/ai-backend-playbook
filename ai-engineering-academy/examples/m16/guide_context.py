from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apps.history_service import fit_window, history_tokens

system = 'Support assistant.'
messages = [{'role': 'user', 'content': 'old question ' * 8}, {'role': 'assistant', 'content': 'old answer ' * 8}, {'role': 'user', 'content': 'latest refund question'}]
kept, dropped = fit_window(system, messages, 12)
assert dropped == 1
assert kept[-1]['content'] == 'latest refund question'
assert history_tokens(system, kept) <= 12
print('context fit: dropped oldest pair, kept latest question')
