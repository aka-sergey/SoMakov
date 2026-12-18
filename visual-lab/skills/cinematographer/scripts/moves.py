"""Camera presets. Local p in [0,1], metric Z-up worlds, angles in degrees."""
import json
from math import atan, atan2, cos, degrees, hypot, isfinite, radians, sin, tan
from pathlib import Path


CATALOG = json.loads((Path(__file__).resolve().parents[1] / 'references' /
                      'moves.json').read_text(encoding='utf-8'))


def _slug(s):
    return ''.join(ch for ch in str(s).casefold() if ch.isalnum())


_BY_NAME = {_slug(k): row['name'] for row in CATALOG for k in
            (row['name'], row['ru'], row['id'], int(row['id']))}


def canonical_name(name):
    """IDs, names with or without slash and exact Russian labels."""
    if not isinstance(name, (str, int)) or isinstance(name, bool):
        raise ValueError('Camera move must be a name or integer ID')
    code = str(name).strip().lstrip('/').strip()
    if _slug(code).isdigit() and not code.isdigit():
        raise ValueError('Use camera IDs 01–60')
    try:
        return _BY_NAME[_slug(code)]
    except KeyError:
        raise ValueError(f'Unknown camera move {name!r}. Choose a name or ID 01–60.') from None


def compatible_params(name, params):
    """Carry over only compatible parameters after changing a preset. Never create a path."""
    name = canonical_name(name)
    if not isinstance(params, dict):
        raise ValueError('Use an object for camera parameters')
    keep = {'aperture'}
    if name not in {'Static','Profile','TopDown','RackFocus','FocusReturn'}:
        keep.add('amount')
    if name in {'Follow','Tracking','Lead','Chase','OverheadTrack','FPV'}:
        if name != 'FPV' or 'eye_path' in params:
            keep.update(('path','times'))
        if name == 'FPV':
            keep.add('eye_path')
    if name in {'RackFocus','FocusReturn','FocusRide'}:
        keep.update(('focus_from','focus_to'))
    if name in {'PushInHold','OrbitHold','ZoomHold'}:
        keep.add('hold')
    if name in {'Wide','Close-up','ExtremeCloseUp','DollyIn','DollyOut','PushInHold',
                'MacroDive','Ground-Skim','PullBackReveal','CrashDolly','MacroReturn',
                'BackwardOrbit','SpiralIn','BoomToPlan','ZoomIn','ZoomOut','SnapZoom',
                'DollyZoom','SnapOut','ZoomHold','ReverseDollyZoom','FocusRide'}:
        keep.add('ratio')
    if name in {'ThreeQuarter','LowAngle','HighAngle','OverShoulder','DriftReveal',
                'Orbit','BackwardOrbit','PendulumSwing','LowArcAround','SpiralIn',
                'HalfOrbit','Revolve','ArcToProfile','RisingOrbit','OrbitHold','Tilt',
                'Pan','Roll','WhipPan','Dutch'}:
        keep.add('angle')
    if name in {'ThreeQuarter','OverShoulder','FPV','Ground-Skim','ThroughGap',
                'Follow','Tracking','Truck','Lead','Chase','DriftReveal','LateralSlider',
                'Sway','OverheadTrack','CounterTrack','Orbit','BackwardOrbit',
                'PendulumSwing','LowArcAround','SpiralIn','HalfOrbit','Revolve',
                'ArcToProfile','RisingOrbit','OrbitHold','Tilt','Pan','Pedestal',
                'DescendingCrane','Roll','WhipPan','Dutch','LiftReveal','RackFocus',
                'FocusReturn','FocusRide'}:
        keep.add('direction')
    return {k:v for k,v in params.items() if k in keep}


def _number(value, key, low=None, high=None):
    if (type(value) not in (int, float) or not isfinite(value)
            or (low is not None and value < low)
            or (high is not None and value > high)):
        raise ValueError(f'Invalid {key}: {value!r}')
    return float(value)


def _vec(p):
    if not isinstance(p, (list, tuple)) or len(p) != 3:
        raise ValueError('Expected an XYZ point')
    return [_number(x, 'coordinate') for x in p]


def _at(point, vector, distance):
    return [x + distance*y for x, y in zip(point, vector)]


def _axis(yaw, pitch):
    a, b = radians(yaw), radians(pitch)
    return [sin(a)*cos(b), -cos(a)*cos(b), sin(b)]


def _heading(vec, fallback):
    return (degrees(atan2(-vec[0], vec[1]))
            if hypot(vec[0], vec[1]) > 1e-8 else fallback)


def _pair(start, end):
    return [dict(start, p=0.0), dict(end, p=1.0)]


def _hold(start, end, terminal):
    return [dict(start, p=0.0), dict(end, p=terminal), dict(end, p=1.0)]


def _fixed(k):
    return _pair(k, k)


def _steps(n):
    return [i/n for i in range(n+1)]


def compile_move(name, base=None, params=None):
    """Compile one move into executable camera.js keys. Never consumes user code."""
    name = canonical_name(name)
    if base is None:
        base = {}
    if params is None:
        params = {}
    if not isinstance(base, dict) or not isinstance(params, dict):
        raise ValueError('Use objects for base and params')
    allowed = {'path','times','amount','direction','angle','hold','focus_from',
               'focus_to','aperture','ratio','eye_path'}
    unknown = set(params) - allowed
    if unknown:
        raise ValueError('Unsupported camera parameters: ' + ', '.join(sorted(unknown)))
    if 'position' in base:
        raise ValueError('Provide target, yaw, pitch, span and fov as base or use explicit shot keys')
    target = _vec(base.get('target', [0, 0, .5]))
    span = _number(base.get('span', 1.5), 'span', 1e-10)
    yaw = _number(base.get('yaw', 0), 'yaw')
    pitch = _number(base.get('pitch', 10), 'pitch', -90, 90)
    fov = _number(base.get('fov', 38), 'fov', .01, 178.99)
    roll = _number(base.get('roll', 0), 'roll')
    amount = _number(params.get('amount', 1), 'amount', .001, 4)
    sign = params.get('direction', 1)
    if sign in ('left','reverse'):
        sign = -1
    elif sign in ('right','forward'):
        sign = 1
    if isinstance(sign, bool) or sign not in (-1, 1):
        raise ValueError('direction must be 1 or -1')
    signed = sign*amount
    t_stop = _number(params.get('hold', .65), 'hold', .01, .99)
    def arc(deg):
        return sign*_number(params.get('angle', deg*amount), 'angle', .001, 1440)
    def ratio(default):
        return _number(params.get('ratio', default**amount), 'ratio', .000001, 1e6)
    d = span/(2*tan(radians(fov/2)))
    eye = _at(target, _axis(yaw, pitch), d)
    right = [cos(radians(yaw)), sin(radians(yaw)), 0.]
    forward = [-right[1], right[0], 0.]
    up = [0., 0., 1.]
    def shift(lateral=0, depth=0, height=0, basepoint=target):
        return _at(_at(_at(basepoint, right, span*lateral), forward, span*depth),
                   up, span*height)
    def key(p=0, **changes):
        pose = dict(p=p, target=list(target), yaw=yaw, pitch=pitch, span=span,
                    fov=fov, roll=roll)
        if 'focus' in base:
            pose['focus'] = _number(base['focus'], 'focus', 1e-10)
        if 'aperture' in base or 'aperture' in params:
            pose['aperture'] = _number(params.get('aperture',base.get('aperture')), 'aperture', 0)
        pose.update(changes)
        _number(pose['pitch'], 'pitch after move', -90, 90)
        _number(pose['fov'], 'fov after move', .00001, 178.999999)
        _number(pose['span'], 'span after move', 1e-14)
        return pose

    def aim(pos, subject, p=0, **kw):
        vector = [x-y for x, y in zip(pos, subject)]
        distance = hypot(*vector)
        if distance <= 1e-10:
            raise ValueError('Eye and target coincide')
        a = degrees(atan2(vector[0], -vector[1])) if hypot(*vector[:2]) > 1e-10 else yaw
        a += 360 * round((yaw-a)/360)
        b = degrees(atan2(vector[2], hypot(*vector[:2])))
        return key(p, position=pos, target=subject, yaw=a, pitch=b,
                   span=2*distance*tan(radians(fov/2)), **kw)

    def optical(factor):
        return key(position=list(eye), span=span*factor,
                   fov=degrees(2*atan(span*factor/(2*d))))

    def swivel(horizontal=0, vertical=0):
        a,b = yaw+horizontal, pitch+vertical
        return key(position=list(eye),target=_at(eye, _axis(a,b), -d),yaw=a,pitch=b)

    def travel():
        if 'path' in params:
            points = [_vec(v) for v in params['path']]
        else:
            points = [shift(signed*(p-.5)*.8, .16*amount*p) for p in (0,1)]
        times = params.get('times', _steps(max(1, len(points)-1)))
        if not isinstance(times, (list, tuple)) or len(times) != len(points) or len(points)<2:
            raise ValueError('Provide at least two XYZ path points with matching times')
        times = [_number(v,'path time',0,1) for v in times]
        if times[0] != 0 or times[-1] != 1 or any(a >= b for a,b in zip(times,times[1:])):
            raise ValueError('times must increase from 0 to 1')
        return list(zip(times, points))

    path_types = {'Follow','Tracking','Lead','Chase','OverheadTrack','FPV'}
    if 'path' in params and name not in path_types:
        raise ValueError('Explicit target path unsupported for '+name)
    if 'eye_path' in params and name != 'FPV':
        raise ValueError('eye_path requires FPV')
    if 'times' in params and 'path' not in params:
        raise ValueError('times requires path')

    # Locked framings. Distances are relative to the chosen composition, not subject size.
    if name == 'Static':
        return _fixed(key())
    if name == 'Wide':
        return _fixed(key(span=span*ratio(1.6)))
    if name == 'Close-up':
        return _fixed(key(span=span*ratio(.46)))
    if name == 'ExtremeCloseUp':
        return _fixed(key(span=span*ratio(.155)))
    if name == 'Profile':
        return _fixed(key(pitch=0,roll=0))
    if name == 'TopDown':
        return _fixed(key(pitch=90,roll=0))
    if name == 'ThreeQuarter':
        return _fixed(key(yaw=yaw+arc(38),pitch=21))
    if name == 'LowAngle':
        return _fixed(key(pitch=-abs(arc(14))))
    if name == 'HighAngle':
        return _fixed(key(pitch=abs(arc(55))))
    if name == 'OverShoulder':
        return _fixed(key(target=shift(.15*signed), yaw=yaw+arc(19),
                          pitch=7,span=.85*span))

    # Axial translations with a fixed lens.
    if name == 'DollyIn':
        return _pair(key(), key(span=span*ratio(.55)))
    if name == 'DollyOut':
        return _pair(key(), key(span=span*ratio(1.85)))
    if name == 'PushInHold':
        return _hold(key(span=span*ratio(1.45)), key(), t_stop)
    if name in ('MacroDive', 'MacroReturn'):
        ratio_end = ratio(1/12)
        return [key(p,span=span*ratio_end**(p if name=='MacroDive' else 1-p))
                for p in (0., .18, .72, 1.)]
    if name == 'FPV':
        if 'path' in params or 'eye_path' in params:
            if 'path' not in params or 'eye_path' not in params:
                raise ValueError('FPV needs both path and eye_path')
            path = travel()
            eyes = [_vec(v) for v in params['eye_path']]
            if len(path) != len(eyes):
                raise ValueError('FPV target and eye paths must have equal lengths')
            return [aim(e,t,p,roll=roll+arc(7)*sin(2*radians(180)*p))
                    for (p,t), e in zip(path, eyes)]
        return [key(p, target=shift(x*signed, y*amount,z*amount), yaw=yaw+angle*signed,
                    pitch=pitch+v*amount,roll=roll+bank*signed,span=span*size**amount)
                for p,x,y,z,angle,v,bank,size in
                [(0.,0,0,0,0,0,0,1),(.26,.26,.18,.04,-9,2,7,.90),
                 (.62,-.13,.53,-.06,5,-2,-6,.76),(1.,0,.82,0,0,0,0,.65)]]
    if name == 'Ground-Skim':
        return [key(p,pitch=2.5,target=shift(.1*signed*(p-.5),p*.55*amount,-.22),
                    span=span*ratio(.66)**p) for p in (0.,.3,.8,1.)]
    if name == 'PullBackReveal':
        return [key(p,span=span*ratio(2.1)**p,pitch=pitch+(53-pitch)*.52*p,
                    target=shift(height=.12*amount*p*p)) for p in (0.,.4,1.)]
    if name == 'CrashDolly':
        return [key(),key(.17),key(.39,span=span*ratio(.34)),
                key(.49,span=span*ratio(.36)),key(1,span=span*ratio(.36))]
    if name == 'ThroughGap':
        return [key(p,target=shift(signed*x,amount*y),yaw=yaw+a*signed)
                for p,x,y,a in ((0.,-.23,-.25,-8),(.35,-.06,.20,-2),
                                (.64,.025,.66,0),(1.,.04,1.05,4))]

    # World-space trajectories. Explicit paths are never multiplied by framing scale.
    if name in path_types:
        path=travel()
        prev=yaw
        keys=[]
        for i,(p,point) in enumerate(path):
            if name=='Follow':
                k=key(p,target=point)
            elif name=='Tracking':
                k=key(p,target=shift(.14*signed,0,.02,point),pitch=0)
            elif name=='OverheadTrack':
                k=key(p,target=point,pitch=90,roll=0,span=span*1.14)
            else:
                before,after=path[max(i-1,0)][1],path[min(i+1,len(path)-1)][1]
                vec=[a-b for a,b in zip(after,before)]
                a=_heading(vec,prev)
                if name=='Lead' and hypot(*vec[:2])>1e-8:
                    a+=180
                prev=a+360*round((prev-a)/360)
                k=key(p,target=point,yaw=prev,pitch=6 if name=='Lead' else 19,
                      span=span*(.88 if name=='Lead' else 1.08))
            keys.append(k)
        return keys
    if name == 'Truck':
        return _pair(key(target=shift(-.35*signed)),key(target=shift(.35*signed)))
    if name == 'DriftReveal':
        return [key(p,target=shift(-.39*signed*(1-p)),yaw=yaw+arc(14)*(p-1))
                for p in (0.,.54,1.)]
    if name == 'LateralSlider':
        return _pair(key(target=shift(-.084*signed),span=span*.54),
                     key(target=shift(.084*signed),span=span*.54))
    if name == 'Sway':
        return [key(p,target=shift(x*signed)) for p,x in
                [(0.,0),(.25,.21),(.75,-.21),(1.,0)]]
    if name == 'CounterTrack':
        return _pair(key(target=shift(.42*signed,0,-.05)),key(target=shift(-.42*signed,0,.09)))

    # Orbit around the original subject; yaw is unwrapped, including a full turn.
    if name == 'Orbit':
        return _pair(key(),key(yaw=yaw+arc(63)))
    if name == 'BackwardOrbit':
        return _pair(key(),key(yaw=yaw+arc(78),span=span*ratio(1.7)))
    if name == 'PendulumSwing':
        return [key(p,yaw=yaw+arc(32)*q) for p,q in
                ((0.,0),(.24,1),(.73,-1),(1.,0))]
    if name == 'LowArcAround':
        return _pair(key(yaw=yaw-arc(34),pitch=3),key(yaw=yaw+arc(34),pitch=3))
    if name == 'SpiralIn':
        return [key(p,yaw=yaw+arc(122)*p,span=span*ratio(.48)**p,
                    pitch=pitch+(6-pitch)*p) for p in (0.,.3,.7,1.)]
    if name == 'HalfOrbit':
        return [key(p,yaw=yaw+arc(180)*p) for p in _steps(4)]
    if name == 'Revolve':
        return [key(p,yaw=yaw+arc(360)*p) for p in _steps(8)]
    if name == 'ArcToProfile':
        return _pair(key(yaw=yaw+arc(40),pitch=22),key(pitch=0,roll=0))
    if name == 'RisingOrbit':
        return [key(p,yaw=yaw+arc(104)*p,pitch=6+56*p) for p in (0.,.34,.66,1.)]
    if name == 'OrbitHold':
        return _hold(key(yaw=yaw-arc(51),pitch=18), key(), t_stop)

    if name == 'Crane':
        return [aim(shift(height=.73*amount*p,basepoint=eye),target,p)
                for p in (0.,.33,.67,1.)]
    if name == 'Tilt':
        return _pair(swivel(),swivel(vertical=-arc(25)))
    if name == 'Pan':
        return _pair(swivel(horizontal=arc(17)),swivel(horizontal=-arc(17)))
    if name == 'Pedestal':
        return _pair(key(target=shift(height=-.29*signed)),key(target=shift(height=.29*signed)))
    if name == 'DescendingCrane':
        return [aim(shift(lateral=-.18*signed*(1-p),height=.82*amount*(1-p),
                          basepoint=eye),target,p) for p in (0.,.5,1.)]
    if name == 'BoomToPlan':
        return _pair(key(pitch=18),key(pitch=90,span=span*ratio(1.55)))
    if name == 'Roll':
        return _pair(key(),key(roll=roll+arc(55)))
    if name == 'WhipPan':
        first=swivel(horizontal=arc(31))
        last=swivel(horizontal=-arc(31))
        return [first,dict(first,p=.39),dict(last,p=.57),dict(last,p=1.)]
    if name == 'Dutch':
        return _fixed(key(roll=roll+arc(13)))
    if name == 'LiftReveal':
        return _pair(key(target=shift(-.34*signed,0,-.30*amount)),
                     key(target=shift(.16*signed,0,.24*amount)))

    # Zoom keeps the optical centre still. Counter-zoom keeps target-plane span still.
    if name == 'ZoomIn':
        return _pair(optical(1),optical(ratio(.48)))
    if name == 'ZoomOut':
        return _pair(optical(1),optical(ratio(1.70)))
    if name in ('SnapZoom','SnapOut'):
        last=optical(ratio(.33 if name=='SnapZoom' else 2.15))
        return [optical(1),dict(optical(1),p=.28),dict(last,p=.42),dict(last,p=1.)]
    if name == 'ZoomHold':
        return _hold(optical(ratio(1.72)),optical(1),t_stop)
    if name in ('DollyZoom','ReverseDollyZoom'):
        f=ratio(.55 if name=='DollyZoom' else 1.75)
        return [key(p,fov=degrees(2*atan(span/(2*d*f**p)))) for p in _steps(6)]
    if name in ('RackFocus','FocusReturn','FocusRide'):
        near=_number(params.get('focus_from',d*.68),'focus_from',1e-10)
        far=_number(params.get('focus_to',d*1.22),'focus_to',1e-10)
        if near==far:
            raise ValueError('Changing focus requires distinct planes')
        if sign<0:
            near,far=far,near
        stop=_number(params.get('aperture',base.get('aperture') or 1.4),'aperture',.01)
        if name=='RackFocus':
            phases=[(0.,near),(.26,near),(.71,far),(1.,far)]
        elif name=='FocusReturn':
            phases=[(0.,near),(.11,near),(.39,far),(.58,far),(.87,near),(1.,near)]
        else:
            phases=[(0.,near),(.18,near),(.79,far),(1.,far)]
        return [key(p,focus=q,aperture=stop,span=span*(ratio(.71)**p if name=='FocusRide' else 1))
                for p,q in phases]
    raise ValueError('Missing implementation for '+name)
