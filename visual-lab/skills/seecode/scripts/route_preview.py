"""A small SeeCode flowchart with a chat adapter. No renderer or network required."""
import re


def short(value, limit=44):
    # Plain text only. Keep diagram directives, links and markup out of labels.
    words = ' '.join(re.sub(r'[^\w .,?!+–—×%-]', ' ', str(value)).split())
    if len(words) <= limit:
        return words
    left = words[:limit-18].rsplit(' ', 1)[0]
    right = words[-15:].split(' ', 1)[-1]
    return f'{left} … {right}'


def preview(steps):
    """Use one numbered source for the in-chat diagram and offline export."""
    if not 4 <= len(steps) <= 6:
        raise ValueError('expected 4–6 steps')
    nodes, edges = [], []
    for i, step in enumerate(steps, 1):
        key = f's{i}'
        label = f'{i}. {short(step)}'
        node = dict(id=key, label=label, row=i-1, col=0)
        if i in (1, len(steps)):
            node['shape'] = 'terminal'
        if i > 1:
            edges.append([nodes[-1]['id'], key])
        nodes.append(node)
    chart = dict(type='flowchart', title='Visual Lab', dir='TB', nodes=nodes, edges=edges)
    chain = ' --> '.join(f'{n["id"]}["{n["label"]}"]' for n in nodes)
    return dict(flowchart=chart, diagram='flowchart TD\n    ' + chain)
