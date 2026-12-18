"""Questions for an audience-first brief. No calls, file access or production.

Director interprets ordinary speech and identifies material ambiguities. This
helper presents the resulting suggestions and unresolved choices. It never
converts defaults, brief text or an earlier response into consent.
"""
from copy import deepcopy
import re

_RU = {
    'purpose': 'Что именно зритель должен увидеть? Можно описать свой вариант или поручить выбор мне.',
    'audience': 'Кто смотрит? Что уже понятно этому человеку и в чём он может ошибиться?',
    'scope': 'Какой случай или исходник берём? Что обязательно показать и где закончить?',
    'output': 'Что сдаём и где смотрят? Уточните формат, длительность, размер и нужные исходники.',
    'look': 'Какое ощущение оставить? Что взять из примера и чего избегать?',
    'camera': 'Кто решает, как снять каждую сцену? Можно добавить, убрать, переставить сцены или описать свой вариант.',
    'action': 'Какой момент нельзя пропустить? Где важен реальный темп, где нужна деталь, повтор или замедление?',
    'sources': 'Нужен конкретный случай или достаточно принципа? Есть материалы для сверки? Где допустима явно обозначенная модель?',
    'labels': 'Что должно читаться без звука? Допустимы ли разрез, метки, масштаб или подписи? Какой язык и обязательный текст?',
    'audio': 'Что оставить из записи? Нужны речь, звуки, музыка, субтитры или тишина?',
    'limits': 'Что нельзя менять? Есть ограничения по движению, срокам, ресурсам или стоимости? Без разрешения нет внешних расходов и публикаций.',
    'success': 'Если остановить показ на одном кадре, что зритель сможет показать пальцем? Какой ошибочный вывод недопустим?',
    'blender': 'Использовать Blender?',
}
_EN = {
    'purpose': 'What exactly should viewers see? Describe your own version or leave the choice to me.',
    'audience': 'Who is watching? What do they already know and what might they mistake for something else?',
    'scope': 'Which case or original are we using? What must be visible and where should the explanation stop?',
    'output': 'What are we delivering and where will people see it? Include format, length, size and source files needed.',
    'look': 'What should it feel like? What should we borrow from your reference or avoid?',
    'camera': 'Who sets the camera for each scene? Add, remove or reorder scenes, or describe your own view.',
    'action': 'Which moment must we catch? What needs real time, a detail, replay or slow motion?',
    'sources': 'Do you need a specific case or the general principle? What can we verify it against? Where is a labelled model acceptable?',
    'labels': 'What should read without sound? Can we use cutaways, marks, scale or labels? Which language and exact wording?',
    'audio': 'What should we keep from the recording? Do you want speech, sounds, music, captions or silence?',
    'limits': 'What must stay unchanged? Any limits on motion, timing, resources or costs? No external spending or publication without permission.',
    'success': 'If you paused on one frame, what could the viewer point to? Which wrong conclusion would count as failure?',
    'blender': 'Use Blender?',
}


def _text(x):
    return ' '.join(x.split()) if isinstance(x, str) and any(c.isalnum() for c in x) else ''


def _context(b):
    d = b.get('discovery') or {}
    if not isinstance(d, dict):
        raise ValueError('discovery must be an object')
    en = _text(d.get('language', b.get('language'))).lower().split('-')[0] == 'en'
    return d, en


def _views(items):
    if items is not None and not isinstance(items, (list, tuple)):
        raise ValueError('supply choices as a list')
    result = []
    for row in items or []:
        if isinstance(row, dict):
            label, why = _text(row.get('label')), _text(row.get('visible'))
            choice = f'{label} — {why}' if label and why else ''
        else:
            choice = _text(row)
        if choice and choice.casefold() not in {x.casefold() for x in result}:
            result.append(choice)
        if len(result) == 3:
            break
    return result if len(result) >= 2 else []


def _goals(b, d, en):
    specific = _views(d.get('goals'))
    if specific:
        return specific
    if b.get('goal') == 'edit':
        return (['Just the requested change', 'Adjust neighbouring elements for legibility too'] if en else
                ['Только указанная правка', 'Также подстроить соседние элементы для читаемости'])
    return (['Observe the event in context', 'Explain why it happens by showing the interaction',
             'Compare conditions to see what changes'] if en else
            ['Увидеть само событие в его окружении', 'Понять причину через взаимодействие участников',
             'Сравнить условия и увидеть, что меняется'])


def _scenes(d, en):
    rows = []
    for scene in d.get('scenes') or []:
        if not isinstance(scene, dict):
            continue
        name, views = _text(scene.get('name')), _views(scene.get('views'))
        if not name or not views:
            continue
        if not re.match(r'^(?:сцена\s+|scene\s+)?\d+(?:[.)\s]|$)', name, re.I):
            name = f'{len(rows)+1}. {name}'
        rows.append(name + ' — ' + ' / '.join(views + ['You choose' if en else 'Оператору']))
    return rows


def tailor(b, form):
    """Return a fresh form. Only current conversation proposals can be displayed."""
    d, en = _context(b)
    labels = _EN if en else _RU
    subject = _text(d.get('subject')) or _text(b.get('subject'))
    proposals = d.get('proposals') or {}
    if not isinstance(proposals, dict):
        raise ValueError('discovery.proposals must be an object')
    out = deepcopy(form)
    for item in out:
        k = item['id']
        title = labels[k]
        if k == 'purpose':
            if subject:
                title = (f'“{subject}”' if en else f'«{subject}»') + '. ' + title
            item['options'] = _goals(b, d, en) + ['Choose for me' if en else 'Предложи решение сам']
        elif k == 'camera':
            item['options'] = (['You choose', 'Choose together', 'I set each scene', 'I set some scenes'] if en else
                               ['Доверяю оператору', 'Выбираем вместе', 'Задаю сам по сценам', 'Часть сцен задам сам'])
            title = '\n'.join([title] + _scenes(d, en))
        elif k == 'blender':
            item['options'] = ['Yes', 'No', 'You decide'] if en else ['Да', 'Нет', 'Реши сам']
            use = _text(d.get('blender_use'))
            if use:
                title += ' ' + use
        elif k == 'action' and b.get('output') == 'still':
            title = ('Where should the eye start and where should it go next?' if en else
                     'Что увидеть первым и куда перевести взгляд дальше?')
        elif k == 'action' and b.get('output') in ('html', 'site', 'both'):
            title = ('What should viewers see first, change themselves, compare and reset?' if en else
                     'Что увидеть первым, что изменить самому, с чем сравнить результат и к какому виду вернуться?')
        elif k == 'audio' and b.get('output') == 'still':
            title = 'Still image. Leave out audio?' if en else 'Статичное изображение. Оставить без звука?'
        proposal = _text(proposals.get(k))
        if k != 'blender' and proposal:
            title += (' My suggestion — ' if en else ' Предлагаю — ') + proposal
        item['title'] = title
    return out


def followups(b):
    """Ask only explicit, still-open forks. No project classification by keywords."""
    d, en = _context(b)
    questions = []
    if d.get('goal_open') is True:
        prompt = ('What should the viewer be able to do?' if en else
                  'Что зритель должен суметь сделать после просмотра?')
        questions.append(prompt + ' ' + ' / '.join(_goals(b, d, en)) +
                         (' / Your version or I choose.' if en else ' / Свой вариант или доверяю выбор.'))
    for fork in d.get('forks') or []:
        if not isinstance(fork, dict):
            raise ValueError('each discovery fork must be an object')
        topic = fork.get('topic')
        if topic not in _RU or topic == 'blender':
            raise ValueError('use a known topic and keep the Blender choice separate')
        decision = _text(fork.get('decision')).casefold().rstrip('?! .')
        if decision and decision not in ('не знаю', 'неясно', 'unknown', 'unsure', 'tbd', 'idk'):
            continue
        if topic == 'purpose' and d.get('goal_open') is True:
            continue
        prompt, options = _text(fork.get('question')), _views(fork.get('options'))
        if not prompt or not options:
            raise ValueError('supply a focused question and two distinct visual consequences')
        question = prompt + ' ' + ' / '.join(options) + (' / Your version.' if en else ' / Свой вариант.')
        if question not in questions:
            questions.append(question)
    return questions[:3]
