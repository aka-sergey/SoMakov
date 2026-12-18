"""An optional look at the current brief, before research or production."""
from route_preview import preview

# Only these fields are needed when comparing an edit with its last render.
REUSE_KEYS = ('intent_hash', 'staging_hash', 'camera_hash', 'camera_answer_hash',
              'shot_hashes', 'master_hash', 'scene_hash')


def baseline(old):
    if old.get('state') in ('preview', 'final'):
        return {k: old[k] for k in REUSE_KEYS if k in old}
    return old.get('baseline', {})


def english(d):
    discovery = d.get('discovery') or {}
    return str(discovery.get('language', d.get('language', 'ru'))).lower().startswith('en')


def outline(d, task, engine):
    """Use the accepted brief, without guessing the cause or claiming the work ran."""
    ru = not english(d)
    def tr(a, b):
        return a if ru else b
    a = d['intake']['answers']
    plan = engine == 'plan_only'
    steps = [tr('Задача — ', 'Subject — ') + d['subject']]
    if task == 'mechanism':
        steps.append(tr('Сверить причину и другое объяснение', 'Check the cause and an alternative'))
    elif d.get('factual') or 'sources' in d.get('needs', []):
        steps.append(tr('Сверить факты с источниками', 'Check the facts against sources'))
    steps.append(tr('План — ' if plan else 'Показать — ', 'Plan — ' if plan else 'Show — ') + a['action'])
    if d['output'] in ('video', 'both', 'still') and task != 'edit':
        view = a['camera']
        if view.casefold() in ('камера на тебе', 'доверяю оператору', 'на усмотрение оператора'):
            view = tr('оператор подберёт по сценам', 'operator picks per scene')
        steps.append(tr('Ракурс — ', 'View — ') + view)
    if plan:
        steps.append(tr('Подготовить только план', 'Prepare a written plan only'))
    else:
        output = {'html': 'HTML', 'site': tr('сайт', 'site'), 'video': tr('ролик', 'video'),
                  'both': tr('ролик и HTML', 'video and HTML'), 'still': tr('кадр', 'still')}[d['output']]
        via = tr(' с Blender', ' with Blender') if engine in ('required', 'selected') else ''
        steps.append(tr('Собрать ', 'Build ') + output + via)
    steps.append(tr('Проверить — ', 'Check — ') + a['success'])
    return preview(steps)


def decision(d, old, task, engine, digest):
    """Return a blocked state or the current user's resolved route choice."""
    req = d['intake']['request_id']
    prior = old if old.get('request_id') == req else {}
    action = d.get('workflow', {})
    if not isinstance(action, dict) or action.get('request_id') != req:
        action = {}
    choice = action.get('choice')
    if choice == 'skip':
        return None, dict(request_id=req, choice='skip')
    # A clarification or internal development pass is still the same job.
    scope = digest([req, d['intake']['answers'], d['intake']['blender'], engine,
                    d['subject'], d['goal'], d['output'], d['stage'], d.get('format')])
    previous = prior.get('workflow') or {}
    if prior.get('state') in ('develop', 'clarify') and previous and choice != 'show':
        if previous.get('choice') == 'skip' and choice is None:
            return None, previous
        if previous.get('choice') == 'start' and previous.get('scope_hash') == scope:
            return None, previous
        # The agreed scope changed or a clarification interrupted the diagram.
        choice = 'show'

    en = english(d)
    pending = dict(request_id=req, intake=d['intake'], discovery=d.get('discovery', {}),
                   user_gaps=d.get('user_gaps', []), calls=0, external_calls=0,
                   load=[], frame_count=0, production_allowed=False, policy='4.4')
    seen = prior.get('state') == 'diagram'
    if choice != 'show' and not seen:
        pending.update(state='offer',
            questions=['Want to see how I’ll do it?' if en else 'Хочешь посмотреть, как я буду действовать?'],
            options=['Show the plan', 'Skip and start'] if en else ['Показать схему', 'Пропустить и начать'])
        return pending, None

    chart = outline(d, task, engine)
    # Bind the button to the full record, including changes hidden by shortened labels.
    brief = {k: v for k, v in d.items() if k != 'workflow'}
    fingerprint = digest([brief, chart['flowchart']])
    if (choice == 'start' and seen and
            prior.get('diagram_hash') == action.get('diagram_hash') == fingerprint):
        return None, dict(request_id=req, choice='start', scope_hash=scope, diagram_hash=fingerprint)
    pending.update(state='diagram', diagram_hash=fingerprint, **chart,
        questions=['Start or change a step?' if en else 'Начинаем или меняем шаг?'],
        options=['Start', 'Change a step'] if en else ['Начать', 'Изменить шаг'])
    return pending, None
