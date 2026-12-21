import sys
a = sys.argv[1]
main = open(a + r'\evidence_dice.md', encoding='utf-8').read()
part = open(a + r'\scripts_dice\evidence_part2.md', encoding='utf-8-sig').read()
marker = '\n### 3.5 Appendix'
assert marker not in main, 'already merged'
main = main.replace('> 进度标记:本文件分阶段落盘。§0–§3 第一批写入;后续章节随审计推进追加。', '> 进度标记:§0–§10 均已写入(分两批落盘)。')
open(a + r'\evidence_dice.md', 'w', encoding='utf-8', newline='\n').write(main.rstrip('\n') + '\n' + part)
t = open(a + r'\evidence_dice.md', encoding='utf-8').read()
print(len(t), t.count('\n'), [l for l in t.splitlines() if l.startswith('## ')])
