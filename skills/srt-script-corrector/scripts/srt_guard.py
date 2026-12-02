#!/usr/bin/env python3
"""Prepare SRT review data and apply agent-reviewed text edits, preserving timing."""
import argparse
import hashlib
import json
from pathlib import Path
import re

TIME = re.compile(r'^(\d{2,}:\d{2}:\d{2},\d{3}) --> (\d{2,}:\d{2}:\d{2},\d{3})$')


def milliseconds(value):
    hours, minutes, tail = value.split(':')
    seconds, millis = tail.split(',')
    if int(minutes) > 59 or int(seconds) > 59:
        raise ValueError(f'无效时间: {value}')
    return ((int(hours) * 60 + int(minutes)) * 60 + int(seconds)) * 1000 + int(millis)


def parse_srt(raw):
    content = raw.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n').strip()
    if not content:
        raise ValueError('SRT 为空')
    cues, warnings = [], []
    for position, block in enumerate(re.split(r'\n[ \t]*\n', content), 1):
        lines = block.split('\n')
        if len(lines) < 3 or not lines[0].isdigit():
            raise ValueError(f'第 {position} 条编号或文本无效')
        match = TIME.fullmatch(lines[1])
        if not match:
            raise ValueError(f'第 {position} 条时间格式无效')
        start, end = map(milliseconds, match.groups())
        if end <= start or not '\n'.join(lines[2:]).strip():
            raise ValueError(f'第 {position} 条时长或文本无效')
        if cues and start < cues[-1]['start_ms']:
            raise ValueError(f'第 {position} 条起始时间倒序')
        if cues and start < cues[-1]['end_ms']:
            warnings.append({'cue': position, 'reason': '与上一条时间重叠，保持原样'})
        cues.append({'position': position, 'index': lines[0], 'time': lines[1],
                     'start_ms': start, 'end_ms': end, 'text': '\n'.join(lines[2:])})
    return cues, warnings


def fingerprint(raw):
    return hashlib.sha256(raw).hexdigest()


def read_inputs(srt, script):
    raw = Path(srt).read_bytes()
    cues, warnings = parse_srt(raw)
    reference = Path(script).read_text(encoding='utf-8-sig')
    if not reference.strip():
        raise ValueError('参考脚本为空')
    return raw, cues, warnings, reference


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def apply_plan(raw, cues, warnings, reference, plan):
    if plan.get('source_sha256') != fingerprint(raw):
        raise ValueError('来源指纹不一致，请重新 prepare')
    edits = plan.get('edits')
    unresolved = plan.get('unresolved')
    if not isinstance(edits, list) or not isinstance(unresolved, list):
        raise ValueError('计划必须包含 edits 和 unresolved 数组')
    updated = [dict(cue) for cue in cues]
    changed, seen = [], set()
    for edit in edits:
        pos = edit.get('cue')
        if type(pos) is not int or not 1 <= pos <= len(cues) or pos in seen:
            raise ValueError(f'无效或重复的修改位置: {pos}')
        seen.add(pos)
        cue = cues[pos - 1]
        if edit.get('before') != cue['text']:
            raise ValueError(f'第 {pos} 条原文不一致')
        after = edit.get('after')
        quote = edit.get('script_quote')
        if (not isinstance(after, str) or not after.strip() or '\r' in after
                or any(not line.strip() for line in after.split('\n'))):
            raise ValueError(f'第 {pos} 条修改后文本无效')
        if edit.get('confidence') != 'high' or not edit.get('reason'):
            raise ValueError(f'第 {pos} 条需要明确理由和 high 置信度')
        if not isinstance(quote, str) or not quote.strip() or quote not in reference:
            raise ValueError(f'第 {pos} 条脚本引用无效')
        if after == cue['text']:
            raise ValueError(f'第 {pos} 条没有实际修改')
        updated[pos - 1]['text'] = after
        changed.append({**edit, 'index': cue['index'], 'time': cue['time']})
    for item in unresolved:
        pos = item.get('cue')
        if type(pos) is not int or not 1 <= pos <= len(cues) or not item.get('reason'):
            raise ValueError(f'无效的待核对项: {pos}')
    content = '\n\n'.join(f"{cue['index']}\n{cue['time']}\n{cue['text']}" for cue in updated) + '\n'
    checked, _ = parse_srt(content.encode('utf-8'))
    if [(c['index'], c['time']) for c in checked] != [(c['index'], c['time']) for c in cues]:
        raise ValueError('输出结构或时间轴发生变化')
    report = {'source_sha256': fingerprint(raw), 'cue_count': len(cues),
              'changed_cues': len(changed), 'unresolved_count': len(unresolved),
              'structure_verified': True, 'changes': changed,
              'unresolved': unresolved, 'warnings': warnings}
    return content, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('prepare', 'apply'):
        child = sub.add_parser(command)
        child.add_argument('--srt', required=True)
        child.add_argument('--script', required=True)
        child.add_argument('--out', required=True)
        if command == 'apply':
            child.add_argument('--plan', required=True)
            child.add_argument('--report', required=True)
    args = parser.parse_args()
    try:
        input_paths = [Path(args.srt).resolve(), Path(args.script).resolve()]
        output_paths = [Path(args.out).resolve()]
        if args.command == 'apply':
            input_paths.append(Path(args.plan).resolve())
            output_paths.append(Path(args.report).resolve())
        if any(path in input_paths for path in output_paths) or len(set(output_paths)) != len(output_paths):
            raise ValueError('输出路径必须互不相同且不能覆盖输入文件')
        if any(path.exists() for path in output_paths):
            raise ValueError('输出文件已存在，请使用新的输出路径')
        raw, cues, warnings, reference = read_inputs(args.srt, args.script)
        if args.command == 'prepare':
            write_json(args.out, {'source_sha256': fingerprint(raw), 'script': reference,
                                  'cues': cues, 'warnings': warnings})
        else:
            plan = json.loads(Path(args.plan).read_text(encoding='utf-8-sig'))
            content, report = apply_plan(raw, cues, warnings, reference, plan)
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(content, encoding='utf-8')
            write_json(args.report, report)
        print(f'完成: {args.out}')
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f'错误: {error}\n')


if __name__ == '__main__':
    main()
