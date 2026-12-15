"""Tiny FL Studio scripting simulator to exercise device_iCON_PlatformNanoAir_FLStudio.py outside FL.

Usage: python -I flsim.py <script.py>
Uses FL's real midi.py / utils.py; every other FL module is a recording stub.
"""
import sys, types, importlib.util, time

FL_LIB = r'C:\Program Files\Image-Line\FL Studio 2025\Shared\Python\Lib'
sys.path.insert(0, FL_LIB)
import midi  # noqa: E402  (FL's real constants)

calls = []


class Stub:
    def __init__(self, name, **overrides):
        self._name = name
        self._over = overrides

    def __getattr__(self, attr):
        if attr in self._over:
            return self._over[attr]

        def f(*a, **k):
            calls.append((self._name + '.' + attr, a))
            return 0
        return f


# --- a small mixer model
state = {'sel': 8, 'vol': {}, 'mute': set(), 'solo': set(), 'arm': set(), 'pos': 0, 'grid': 384, 'songlen0': False}
for t in range(0, 30):
    state['vol'][t * 1000 + midi.REC_Mixer_Vol] = 0.1 + 0.03 * t   # each track a different volume
state['vol'][midi.REC_MainVol] = 0.8


def getTrackPluginId(t, slot):
    return t * 1000 + slot


def getEventValue(eid, *a):
    return round(state['vol'].get(eid, 0.5) * midi.FromMIDI_Max)


def automateEvent(eid, value, *a):
    calls.append(('mixer.automateEvent', (eid, value)))
    if len(a) >= 3 and a[2]:  # isIncrement: knobs step by value * res
        res = a[3] if len(a) >= 4 else 0.01
        state['vol'][eid] = min(1.0, max(0.0, state['vol'].get(eid, 0.5) + value * res))
    else:
        state['vol'][eid] = value / midi.FromMIDI_Max
    return 0


def rec(name, ret=0):
    def f(*a, **k):
        calls.append((name, a))
        return ret
    return f


# --- screen models: the LCD (2 rows x 56 characters) and the 10-digit time display
state['tempo'] = 140.0
toggles = {'metro': 0, 'looprec': 0, 'precount': 0, 'snap': 3, 'loopmode': 0}
LCD = [' '] * 112
DIG = [0] * 10


def lcd_sysex(b):
    calls.append(('device.midiOutSysex', (b,)))
    if bytes(b[:6]) == bytes([0xF0, 0, 0, 0x66, 0x14, 0x12]):
        off = b[6]
        for i, ch in enumerate(b[7:-1]):
            if off + i < 112:
                LCD[off + i] = chr(ch)


def out_msg(m):
    calls.append(('device.midiOutMsg', (m,)))
    if (m & 0xFF) == 0xB0 and 0x40 <= ((m >> 8) & 0x7F) <= 0x49:
        DIG[0x49 - ((m >> 8) & 0x7F)] = (m >> 16) & 0x7F


def global_transport(cmd, val, *a):
    calls.append(('transport.globalTransport', (cmd, val) + a))
    if val:
        if cmd == midi.FPT_Metronome:
            toggles['metro'] ^= 1
        elif cmd == midi.FPT_LoopRecord:
            toggles['looprec'] ^= 1
        elif cmd == midi.FPT_CountDown:
            toggles['precount'] ^= 1
        elif cmd == midi.FPT_Snap:
            toggles['snap'] = 0 if toggles['snap'] == 3 else 3
        elif cmd == midi.FPT_Loop:
            toggles['loopmode'] ^= 1
    return midi.GT_Global


def base_track_select(index, step):
    calls.append(('device.baseTrackSelect', (index, step)))
    if index == 1:
        state['sel'] = max(0, min(29, state['sel'] + step))


def value_string(eid, v):
    if eid == midi.REC_Tempo:
        return '%.3f' % v
    if v > 100000:  # FL 2025: given a value on getEventValue's scale (0..2^30), FL answers 'INFdB'
        return 'INFdB'
    if (eid - midi.REC_Mixer_Pan) % 1000 == 0:  # a track's pan
        p = v / 12800
        if abs(p - 0.5) < 0.005:
            return 'Centered'
        return '%d%% %s' % (round(abs(p - 0.5) * 200), 'left' if p < 0.5 else 'right')
    return '%.1fdB' % (v / 12800 * 10 - 10)  # getAutoSmoothEventValue's scale works


def track_volume(t, mode=0):
    v = state['vol'].get(t * 1000 + midi.REC_Mixer_Vol, 0.5)
    if mode == 1:
        return v * 10 - 10 if v > 0 else float('-inf')
    return v


mixer = Stub('mixer',
             trackNumber=lambda: state['sel'],
             setTrackNumber=lambda t, *a: (calls.append(('mixer.setTrackNumber', (t,))), state.__setitem__('sel', t)),
             getTrackName=lambda t, *a: 'Master' if t == 0 else 'Insert %d' % t,
             getCurrentTempo=lambda *a: state['tempo'],
             getTrackPluginId=getTrackPluginId,
             getEventValue=getEventValue,
             automateEvent=automateEvent,
             getAutoSmoothEventValue=lambda eid: round(state['vol'].get(eid, 0.5) * 12800),
             getEventIDValueString=value_string,
             getTrackVolume=track_volume,
             getEventIDName=lambda eid: 'E%d' % eid,
             trackCount=lambda: 30,
             isTrackArmed=lambda t: t in state['arm'],
             isTrackSolo=lambda t: t in state['solo'],
             isTrackEnabled=lambda t: t not in state['mute'],
             enableTrack=lambda t: (calls.append(('mixer.enableTrack', (t,))), state['mute'].symmetric_difference_update({t})),
             armTrack=lambda t: (calls.append(('mixer.armTrack', (t,))), state['arm'].symmetric_difference_update({t})),
             soloTrack=lambda t, *a: calls.append(('mixer.soloTrack', (t,))),
             getTrackPeaks=lambda *a: 0.0,
             getTrackRecordingFileName=lambda t: 'f.wav',
             getRouteSendActive=lambda a, b: 0,
             isTrackPluginValid=lambda *a: False,
             isTrackAutomationEnabled=lambda *a: False,
             remoteFindEventValue=lambda *a: -1)
device = Stub('device', isAssigned=lambda: True, dispatchReceiverCount=lambda: 0, getPortNumber=lambda: 1,
              midiOutMsg=out_msg, midiOutNewMsg=rec('device.midiOutNewMsg'),
              midiOutSysex=lcd_sysex, baseTrackSelect=base_track_select)
transport = Stub('transport', globalTransport=global_transport, isPlaying=lambda: 0,
                 # measured in FL 2025 (2026-12-14): with an empty Playlist the song length is 0 and getSongPos returns 0 in every mode
                 getSongPos=lambda mode=-1: (0 if state['songlen0'] else state['pos']) if mode == midi.SONGLENGTH_ABSTICKS else 0.0,
                 setSongPos=lambda v, mode=-1: (calls.append(('transport.setSongPos', (v, mode))), state.__setitem__('pos', v)),
                 getLoopMode=lambda: toggles['loopmode'], isRecording=lambda: 0)
ui = Stub('ui', getProgTitle=lambda: 'FL Studio', getVersion=lambda *a: '25.2.5', getFocused=lambda w: 0,
          getSnapMode=lambda: toggles['snap'], getTimeDispMin=lambda: 0, isLoopRecEnabled=lambda: toggles['looprec'],
          getHintMsg=lambda: 'hint', isInPopupMenu=lambda: 0, getFocusedFormCaption=lambda: 'Mixer - Insert 3',
          isClosing=lambda: 0, showWindow=rec('ui.showWindow'))
general = Stub('general', getUndoLevelHint=lambda: '1/5', getChangedFlag=lambda: 0, getRecPPQ=lambda: 96, getRecPPB=lambda: 384,
               getUseMetronome=lambda: toggles['metro'], getPrecount=lambda: toggles['precount'])
playlist = Stub('playlist', getVisTimeBar=lambda: 1, getVisTimeStep=lambda: 0, getVisTimeTick=lambda: 0)
channels = Stub('channels', getChannelName=lambda i: 'Kick Drum', channelNumber=lambda: 0)
patterns = Stub('patterns', getPatternName=lambda i: 'Pattern %d' % i, patternNumber=lambda: 1)
for name, mod in [('mixer', mixer), ('device', device), ('transport', transport), ('ui', ui), ('general', general),
                  ('playlist', playlist), ('channels', channels), ('patterns', patterns),
                  ('arrangement', Stub('arrangement', currentTime=lambda snap=0: (int((state['pos'] + state['grid'] // 2) // state['grid']) * state['grid']) if snap else state['pos'])), ('launchMapPages', Stub('launchMapPages'))]:
    sys.modules[name] = mod


class Ev:
    def __init__(self, status, d1, d2):
        self.midiId = status & 0xF0
        self.midiChan = status & 0x0F
        self.midiChanEx = self.midiChan
        self.data1, self.data2 = d1, d2
        self.pmeFlags = midi.PME_System | midi.PME_System_Safe
        self.handled = False
        self.inEv = self.outEv = 0
        self.isIncrement = 0


spec = importlib.util.spec_from_file_location('nano', sys.argv[1])
nano = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nano)
S = nano.MackieCU
fails = 0


class FakeTime:
    """the script's clock, moved by hand so the screen's time-outs and read-backs can be tested"""
    def __init__(self):
        self.t = 1000.0

    def time(self):
        return self.t

    def ctime(self, *a):
        return 'now'


clock = FakeTime()
nano.time = clock
nano.NanoSelBlink = 0  # the mark has its own checks at the end of F
nano.NanoSelMark = False


def check(cond, what):
    global fails
    print(('PASS ' if cond else 'FAIL ') + what)
    if not cond:
        fails += 1


def note(n, v):
    S.OnMidiMsg(Ev(0x90, n, v))


def cc(n, v):
    S.OnMidiMsg(Ev(0xB0, n, v))


def pb_out(ch):
    """last pitch-bend value sent to the device on channel ch"""
    for name, a in reversed(calls):
        if name in ('device.midiOutNewMsg', 'device.midiOutMsg') and (a[0] & 0xFF) == 0xE0 + ch:
            m = a[0]
            return ((m >> 8) & 0x7F) | (((m >> 16) & 0x7F) << 7)
    return None


S.OnInit()
S.OnRefresh(0xFFFF)
for _ in range(3):
    S.OnIdle()
check(True, 'OnInit / OnRefresh / OnIdle run without exceptions')

# A. fader follows the selected track
state['sel'] = 9
calls.clear()
S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
exp9 = S.AlphaTrack_LevelToSlider(getEventValue(9 * 1000 + midi.REC_Mixer_Vol))
check(all(pb_out(ch) == exp9 for ch in range(8)), 'selection -> track 9 volume sent on strips 1-8 (%s)' % exp9)
state['sel'] = 8
calls.clear()
S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
exp8 = S.AlphaTrack_LevelToSlider(getEventValue(8 * 1000 + midi.REC_Mixer_Vol))
check(pb_out(3) == exp8 and exp8 != exp9, 'selection -> back to track 8 (%s), strip 4 moved' % exp8)

# selected track volume changed elsewhere (track not in the bank)
state['sel'] = 20
S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
state['vol'][20 * 1000 + midi.REC_Mixer_Vol] = 0.33
calls.clear()
S.OnDirtyMixerTrack(20)
S.OnRefresh(midi.HW_Dirty_Mixer_Controls)
check(pb_out(3) == S.AlphaTrack_LevelToSlider(round(0.33 * midi.FromMIDI_Max)), 'selected track 20 volume change -> fader updated')

# fader moved by hand on strip 4 -> selected track volume
start = pb_out(3) + 300  # the hand moves the fader from where the motor put it
calls.clear()
S.OnMidiMsg(Ev(0xE3, start & 0x7F, start >> 7))
autos = [a for n, a in calls if n == 'mixer.automateEvent']
check(autos and autos[0][0] == 20 * 1000 + midi.REC_Mixer_Vol, 'hand move on strip 4 -> automates track 20 volume')

# Mute / Solo / Rec act on the selected track
calls.clear()
note(0x13, 127); note(0x13, 0)
check(('mixer.enableTrack', (20,)) in calls, 'Mute (strip 4) -> mutes selected track 20')
calls.clear()
note(0x03, 127); note(0x03, 0)
check(('mixer.armTrack', (20,)) in calls, 'Rec (strip 4) -> arms selected track 20')
calls.clear()
note(0x0B, 127); note(0x0B, 0)
check(('mixer.soloTrack', (20,)) in calls, 'Solo (strip 4) -> solos selected track 20')

# master strip keeps FL's behaviour
calls.clear()
S.OnMidiMsg(Ev(0xE8, 0, 100))
autos = [a for n, a in calls if n == 'mixer.automateEvent']
check(autos and autos[0][0] == midi.REC_MainVol, 'master fader -> Main volume (unchanged)')

# B. wheel modes: hold + wheel = momentary, tap = latch
note(0x3F, 127); cc(0x3C, 1); note(0x3F, 0)
check(S.JogSource == 0, 'hold Mixer + turn wheel -> off after release')
note(0x3F, 127); note(0x3F, 0)
check(S.JogSource == 0x3F, 'tap Mixer -> stays on')
calls.clear()
cc(0x3C, 1)
check(any(n == 'device.baseTrackSelect' for n, a in calls), 'wheel while Mixer latched -> selects next mixer track')
note(0x3F, 127); note(0x3F, 0)
check(S.JogSource == 0, 'tap Mixer again -> off')

# Undo tap, Loop, Zoom (from earlier rounds)
calls.clear()
note(0x3C, 127); note(0x3C, 0)
check(any(n == 'transport.globalTransport' and a[0] == midi.FPT_UndoUp for n, a in calls), 'Undo tap -> FPT_UndoUp')
calls.clear()
note(0x56, 127); note(0x56, 0)
check(any(n == 'transport.globalTransport' and a[0] == midi.FPT_LoopRecord for n, a in calls), 'Loop -> loop recording')
note(0x64, 127); note(0x64, 0)
calls.clear()
note(0x60, 127); note(0x60, 0)
check(any(n == 'transport.globalTransport' and a[0] == midi.FPT_VZoomJog for n, a in calls), 'Zoom + up -> vertical zoom')
note(0x64, 127); note(0x64, 0)
check(S.JogSource == 0, 'Zoom off again')


# C. the Nano's small screen (round 6): top line = LCD row 2 (offset 56), bottom line = row 1 (offset 0)
def screen(strip=None):
    """the Nano's own small screen = the square of the strip the fader is on (round 8 learns it; 0 before)"""
    if strip is None:
        strip = max(0, getattr(S, 'NanoStrip', 0))
    top = ''.join(LCD[56 + 7 * strip:63 + 7 * strip])
    bottom = ''.join(LCD[7 * strip:7 + 7 * strip])
    top = top.rstrip()
    if top.startswith(' '):  # round 13: column 1 of a track name is kept for the selection mark
        top = top[1:]
    return (top, bottom.rstrip())


def raw_top(strip):
    return ''.join(LCD[56 + 7 * strip:63 + 7 * strip])


def squares():
    return [screen(k) for k in range(8)]


def on_all_strips():
    return all(screen(k) == screen(0) for k in range(8))


def wait(seconds):
    """let time pass in small steps, with FL calling OnIdle about every 20 ms"""
    end = clock.t + seconds
    while clock.t < end:
        clock.t = min(end, clock.t + 0.02)
        S.OnIdle()


def digits():
    out = ''
    for v in DIG:
        c = v & 0x3F
        out += chr(c) if c >= 0x20 else ' '
        if v & 0x40:
            out += '.'
    return out


def tap(n):
    note(n, 127)
    note(n, 0)


if getattr(nano, 'NanoScreen', False):
    vid20 = 20 * 1000 + midi.REC_Mixer_Vol
    state['vol'][vid20] = 0.8
    state['sel'] = 20
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    wait(3)
    check(screen() == ('Ins 20', '-2.0dB') and (on_all_strips() or getattr(S, 'NanoStrip', -1) >= 0), 'normal view: selected track on top, its volume below %r' % (screen(),))
    S.UpdateMeterMode()
    wait(1)
    check('.' not in ''.join(LCD[56:]), 'no meter split marks on the top line')

    tap(0x57); wait(0.2)
    check(screen() == ('METRO', 'ON'), 'Metronome -> METRO / ON %r' % (screen(),))
    tap(0x57); wait(0.2)
    check(screen() == ('METRO', 'OFF'), 'Metronome again -> METRO / OFF %r' % (screen(),))
    wait(1.5)
    check(screen() == ('Ins 20', '-2.0dB'), 'message gone -> normal view again %r' % (screen(),))
    tap(0x56); wait(0.2)
    exp = 'ON' if toggles['looprec'] else 'OFF'
    check(screen() == ('LOOPREC', exp), 'Loop -> LOOPREC / %s %r' % (exp, screen()))
    tap(0x56); wait(0.2)
    exp = 'ON' if toggles['looprec'] else 'OFF'
    check(screen() == ('LOOPREC', exp), 'Loop again -> LOOPREC / %s %r' % (exp, screen()))
    note(0x54, 127); tap(0x56); note(0x54, 0); wait(0.2)
    check(screen() == ('SNAP', 'ON'), 'Shift + Loop -> SNAP / ON %r' % (screen(),))
    tap(0x58); wait(0.2)
    check(screen() == ('3..2..1', 'ON'), 'Count-in -> 3..2..1 / ON %r' % (screen(),))
    tap(0x5A); wait(0.2)
    check(screen() == ('MODO', 'SONG'), 'Pattern/Song -> MODO / SONG %r' % (screen(),))
    tap(0x10); wait(0.2)
    exp = 'ON' if 20 in state['mute'] else 'OFF'
    check(screen() == ('MUTE', exp), 'Mute -> MUTE / %s %r' % (exp, screen()))
    tap(0x10); wait(0.2)
    exp = 'ON' if 20 in state['mute'] else 'OFF'
    check(screen() == ('MUTE', exp), 'Mute again -> MUTE / %s %r' % (exp, screen()))
    tap(0x50); wait(0.5)
    check(screen() == ('SAVE', 'OK'), 'Save -> SAVE / OK %r' % (screen(),))
    tap(0x3C); wait(0.2)
    check(screen() == ('UNDO', '1/5'), 'Undo tap -> UNDO / level %r' % (screen(),))
    tap(0x28); wait(0.1)
    check(screen() == ('PAN', 'PAGINA'), 'Pan page button -> PAN / PAGINA %r' % (screen(),))
    wait(1.5)

    tap(0x3F); wait(0.1)
    check(screen() == ('MIXER', 'Ins 20'), 'Mixer mode on -> MIXER / current track %r' % (screen(),))
    cc(0x3C, 1); wait(0.1)
    check(screen() == ('MIXER', 'Ins 21'), 'wheel in Mixer mode -> next track shown %r' % (screen(),))
    tap(0x3F); wait(0.1)
    check(screen() == ('MIXER', 'OFF'), 'Mixer mode off -> MIXER / OFF %r' % (screen(),))
    wait(1.5)
    check(screen()[0] == 'Ins 21', 'then the normal view of the new track %r' % (screen(),))
    tap(0x41); wait(0.1)
    check(screen() == ('TEMPO', '140'), 'Tempo mode -> TEMPO / 140 %r' % (screen(),))
    check(digits().strip() == '140.00', 'Tempo mode -> digits show 140.00 (%r)' % digits())
    tap(0x41); wait(1.5)
    check('.' not in digits(), 'Tempo mode off -> digits show the song position again (%r)' % digits())
    tap(0x40); wait(0.1)
    check(screen() == ('CHANNEL', 'KickDrm'), 'Channel mode -> CHANNEL / channel name %r' % (screen(),))
    tap(0x40); wait(1.5)
    tap(0x3E); wait(0.1)
    check(screen() == ('PATTERN', 'Pat 1'), 'Pattern mode -> PATTERN / Pat 1 %r' % (screen(),))
    tap(0x3E); wait(1.5)
    tap(0x4C); wait(0.1)
    check(screen() == ('WINDOW', 'Mixer'), 'Window mode -> WINDOW / Mixer %r' % (screen(),))
    tap(0x4C); wait(1.5)
    tap(0x64); wait(0.1)
    check(screen() == ('ZOOM', 'ON'), 'Zoom -> ZOOM / ON %r' % (screen(),))
    tap(0x64); wait(1.5)

    S.OnMidiMsg(Ev(0xE0, 0, 100)); wait(0.05)
    check(screen()[0] == 'Ins 21' and S.NanoTemp is None, 'fader move -> normal view stays (track + live volume) %r' % (screen(),))
    S.OnMidiMsg(Ev(0xE8, 0, 90)); wait(0.05)
    check(screen()[0] == 'MASTER', 'master fader -> MASTER / value %r' % (screen(),))
    wait(1.5)

    P = S.NanoParse
    check(P('Control smoothing on') == ('SMOOTH', 'ON'), 'parse: smoothing')
    check(P('Zoom on: up/down = vertical, left/right = horizontal') == ('ZOOM', 'ON'), 'parse: zoom on')
    check(P('Linked to FL Studio (25.2.5)') == ('FL', 'LISTO'), 'parse: linked')
    check(P('Insert 3 - Pan: 25% left') == ('Pan', '25%L'), 'parse: knob %r' % (P('Insert 3 - Pan: 25% left'),))
    check(P('Cut') == ('Cut', ''), 'parse: short message')
    check(P('Horizontal meters mode') == ('METERS', 'HORIZ'), 'parse: meters')
    check(P('Pattern off') == ('PATTERN', 'OFF'), 'parse: mode off')
    check(nano.NanoAbbrev('Insert 125') == 'Ins 125' and nano.NanoAbbrev('Kick Drum') == 'KickDrm', 'names squeezed to 7 characters')
    check(nano.NanoShort('-inf dB') == '-INF dB' and nano.NanoShort('-3.2 dB') == '-3.2dB', 'values squeezed')
    check(nano.NanoFit('Canci' + chr(0xF3) + 'n') == 'Cancion', 'accents folded')

    state['sel'] = 501
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel | midi.HW_Dirty_Mixer_Controls); wait(0.8)
    check(screen()[0] == nano.NanoTrackTop(S.NanoLastGood).strip() and S.NanoFollow(0) and S.NanoTrack(0) == S.NanoLastGood, 'invalid selection 501 -> the fader and the screen keep the last valid track %r' % (screen(),))
    state['sel'] = 20
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel); wait(0.2)
    check(not S.NanoErr, 'no screen errors reported')
    S.OnDeInit()
    check(screen() == ('', ''), 'script stops -> screen cleared %r' % (screen(),))


# D. no flicker (round 7): every state the screen goes through, over time, with FL's control smoothing modelled
if getattr(nano, 'NanoScreen', False) and hasattr(S, 'NanoFlush'):
    S.OnInit()
    target = {}

    def automate_smooth(eid, value, *a):
        calls.append(('mixer.automateEvent', (eid, value)))
        target[eid] = value / midi.FromMIDI_Max
        return 0

    mixer._over['automateEvent'] = automate_smooth
    mixer._over['getAutoSmoothEventValue'] = lambda eid: round(target.get(eid, state['vol'].get(eid, 0.5)) * 12800)
    timeline = []

    def sysex_rec(b):
        lcd_sysex(b)
        if bytes(b[:6]) == bytes([0xF0, 0, 0, 0x66, 0x14, 0x12]):
            timeline.append((clock.t, screen()))

    device._over['midiOutSysex'] = sysex_rec

    def tick(seconds):
        end = clock.t + seconds
        while clock.t < end - 1e-9:
            clock.t = min(end, clock.t + 0.02)
            for eid, tv in target.items():  # smoothing: the real value moves towards what the fader asked for
                cur = state['vol'].get(eid, tv)
                state['vol'][eid] = cur + (tv - cur) * 0.25
            S.OnIdle()

    max_writes = [0]

    def shown_states(fn, settle=2.0):
        """the screen as the eye sees it: the last state of every moment (both lines are written in the same OnIdle)"""
        timeline.clear()
        start = screen()
        t0 = clock.t
        fn()
        tick(settle)
        frames = {}
        for t, scr in timeline:
            frames.setdefault(round(t, 6), []).append(scr)
        max_writes[0] = max([max_writes[0]] + [len(v) for v in frames.values()])
        out = [(t0, start)]
        for t in sorted(frames):
            scr = frames[t][-1]
            if out[-1][1] != scr:
                out.append((t, scr))
        return [(t - t0, scr) for t, scr in out], clock.t - t0

    def durations(states, total):
        return [(round((states[i + 1][0] if i + 1 < len(states) else total) - t, 3), scr) for i, (t, scr) in enumerate(states)]

    def db(s):
        try:
            return float(s.replace('dB', ''))
        except ValueError:
            return None

    state['sel'] = 20
    state['vol'][vid20] = 0.8
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    tick(2.5)  # 'FL / LISTO' gone

    def fader_down():
        for k in range(15):  # the hand pulls the fader down, one event every 30 ms
            v = 12000 - k * 250
            S.OnMidiMsg(Ev(0xE0, v & 0x7F, v >> 7))
            tick(0.03)

    st, total = shown_states(fader_down)
    tops = set(s[1][0] for s in st)
    vals = [db(s[1][1]) for s in st]
    check(tops == {'Ins 20'}, 'D fader (normal view): the top line never changes %r' % (tops,))
    check(None not in vals and all(b <= a for a, b in zip(vals, vals[1:])), 'D fader (normal view): the value only goes down, never back %r' % (vals,))
    check(len(st) - 1 <= 25, 'D fader (normal view): no more than one update per 40 ms (%d updates)' % (len(st) - 1))

    def metro():
        note(0x57, 127)
        tick(0.05)
        note(0x57, 0)

    st, total = shown_states(metro)
    d = durations(st, total)
    m = [x for x in d if x[1][0] == 'METRO']
    check(len(st) == 3 and len(m) == 1 and m[0][0] >= 1.4, 'D Metronome: one message, readable 1.5 s, then the normal view %r' % (d,))

    def metro_fl_hint():  # FL's own text for the same action arrives after the confirmation is up
        metro()
        tick(0.3)
        S.OnSendTempMsg('Metronome on', 500)

    st, total = shown_states(metro_fl_hint)
    check([s[1][0] for s in st][1:] == ['METRO', 'Ins 20'], "D Metronome + FL's own text afterwards: the confirmation stays %r" % ([s[1] for s in st],))

    def metro_then_mute():
        note(0x57, 127)
        note(0x57, 0)
        tick(0.4)
        note(0x10, 127)
        note(0x10, 0)

    st, total = shown_states(metro_then_mute)
    check([s[1][0] for s in st][1:] == ['METRO', 'MUTE', 'Ins 20'], 'D a new press replaces the message %r' % ([s[1] for s in st],))
    tap(0x10)  # unmute, metronome back
    tap(0x57)
    tick(2)

    def mixer_tap():
        note(0x3F, 127)
        tick(0.05)
        note(0x3F, 0)

    st, total = shown_states(mixer_tap)
    check([s[1] for s in st][1:] == [('MIXER', 'Ins 20')], 'D Mixer mode on: straight to MIXER / track, no ON flash %r' % ([s[1] for s in st],))

    def wheel3():
        for k in range(3):
            cc(0x3C, 1)
            tick(0.15)

    st, total = shown_states(wheel3)
    check([s[1] for s in st][1:] == [('MIXER', 'Ins 21'), ('MIXER', 'Ins 22'), ('MIXER', 'Ins 23')], 'D wheel in Mixer mode: only the track changes %r' % ([s[1] for s in st],))

    state['vol'][23 * 1000 + midi.REC_Mixer_Vol] = 0.8
    st, total = shown_states(fader_down)
    during = [s for s in st[1:] if s[1][0] != 'MIXER']
    tops = set(s[1][0] for s in during)
    vals = [db(s[1][1]) for s in during]
    check(tops == {'Ins 23'} and None not in vals and all(b <= a for a, b in zip(vals, vals[1:])), 'D fader in Mixer mode: the track on top, the value only goes down %r' % ([s[1] for s in st],))
    check(st[-1][1] == ('MIXER', 'Ins 23'), 'D fader in Mixer mode: back to MIXER / track afterwards %r' % (st[-1][1],))

    st, total = shown_states(mixer_tap)  # tap again: mode off
    d = durations(st, total)
    check(len(d) == 3 and d[1][1] == ('MIXER', 'OFF') and d[1][0] >= 1.1 and d[2][1][0] == 'Ins 23', 'D Mixer mode off: MIXER / OFF readable, then the normal view, nothing in between %r' % (d,))

    def undo_tap():
        note(0x3C, 127)
        tick(0.05)
        note(0x3C, 0)

    st, total = shown_states(undo_tap)
    tops = [s[1][0] for s in st][1:]
    check(len(tops) >= 2 and all(t == 'UNDO' for t in tops[:-1]) and tops[-1] == 'Ins 23', 'D Undo tap: UNDO stays up until the normal view, no flash %r' % ([s[1] for s in st],))

    def master_move():
        S.OnMidiMsg(Ev(0xE8, 0, 100))
        tick(0.06)
        S.OnMidiMsg(Ev(0xE8, 0, 90))

    st, total = shown_states(master_move)
    check(len(st) >= 3 and all(s[1][0] == 'MASTER' for s in st[1:-1]) and st[-1][1][0] == 'Ins 23', 'D master fader: MASTER stays on top while it moves %r' % ([s[1] for s in st],))

    def no_selection_blip():  # FL without a valid selected track for a moment
        state['sel'] = 501
        S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
        tick(0.2)
        state['sel'] = 23
        S.OnRefresh(midi.HW_Dirty_Mixer_Sel)

    st, total = shown_states(no_selection_blip, 0.5)
    check(all(s[1][0] != 'MIXER' for s in st), 'D a moment without a selected track: no MIXER / - flash %r' % ([s[1] for s in st],))

    check(S.NanoParse('Menu - View ~') == ('Menu', 'View'), "D FL's menu hint 'Menu - View ~' -> Menu / View %r" % (S.NanoParse('Menu - View ~'),))
    state['vol'][23 * 1000 + midi.REC_Mixer_Vol] = 0.8
    t1 = nano.NanoVolText(23)
    state['vol'][23 * 1000 + midi.REC_Mixer_Vol] = 0
    t2 = nano.NanoVolText(23)
    check(t1 == '-2.0dB' and t2 == '-INF dB', 'D volume text from FL dB: %r, silent -> %r' % (t1, t2))
    check(max_writes[0] <= 2, 'D never more than the two lines written in one moment (max %d writes)' % max_writes[0])
    check(not S.NanoErr, 'D no screen errors reported')
    S.OnDeInit()

# E. the external 8-square screen (round 8): one channel per square, the fader's square = the selected track
if getattr(nano, 'NanoScreen', False) and hasattr(S, 'NanoStripView'):
    specE = importlib.util.spec_from_file_location('nanoE', sys.argv[1])
    nanoE = importlib.util.module_from_spec(specE)
    specE.loader.exec_module(nanoE)
    nanoE.time = clock
    nanoE.NanoSelBlink = 0
    nanoE.NanoSelMark = False
    S = nanoE.MackieCU  # the helpers (note, cc, tap, screen, wait) use this fresh instance from here on
    mixer._over['automateEvent'] = automateEvent
    mixer._over['getAutoSmoothEventValue'] = lambda eid: round(state['vol'].get(eid, 0.5) * 12800)
    device._over['midiOutSysex'] = lcd_sysex
    state['sel'] = 20
    state['vol'][vid20] = 0.8
    S.OnInit()
    S.OnRefresh(0xFFFF)
    wait(2.5)
    sq = squares()
    check(S.NanoStrip == -1 and sq[3] == ('Ins 20', '-2.0dB') and all(sq[k][0] == 'Ins %d' % (17 + k) and sq[k][1].endswith('dB') for k in range(8)), 'E before the fader is touched: the group 17-24 is shown, each square its channel and its dB %r' % (sq,))
    note(0x6E, 127)
    note(0x6E, 0)
    wait(0.2)
    sq = squares()
    check(S.NanoStrip == 6 and sq[6] == ('Ins 20', '-2.0dB'), 'E fader touched on strip 7: its square shows the selected track %r' % (sq[6],))
    check(all(sq[k][0] == 'Ins %d' % (k + 17) and sq[k][1].endswith('dB') for k in range(8) if k != 6), 'E the other squares: their bank channel and its dB %r' % (sq,))
    tap(0x57)
    wait(0.2)
    sq = squares()
    check(all(s == ('METRO', 'ON') for s in sq), 'E Metronome: the message covers all 8 squares %r' % (sq,))
    wait(1.6)
    sq = squares()
    check(sq[0] == ('Ins 17', '-3.9dB') and sq[6] == ('Ins 20', '-2.0dB'), 'E after the message: one channel per square again %r' % ([sq[0], sq[6]],))
    tap(0x57)
    wait(1.8)
    tap(0x3F)
    wait(0.1)
    sq = squares()
    check(sq[6] == ('MIXER', 'Ins 20') and sq[0] == ('Ins 17', '-3.9dB'), 'E Mixer mode: only the fader square shows MIXER / track %r' % ([sq[0], sq[6]],))
    tap(0x3F)
    wait(1.5)
    cc(0x10, 3)
    wait(0.1)
    sq = squares()
    check(sq[0][0] == 'Ins 17' and sq[0][1].endswith('%R') and sq[6] == ('Ins 20', '-2.0dB') and sq[3] == ('Ins 20', '-2.0dB') and sq[1] == ('Ins 18', '-3.6dB'), 'E knob 1 turned: square 1 shows its new pan live, no full-screen message %r' % (sq,))
    cc(0x16, 3)
    wait(0.1)
    sq = squares()
    check(sq[6][0] == 'Ins 23' and sq[6][1].endswith('%R'), 'E knob of the fader strip: its channel and value in the fader square for a moment %r' % (sq[6],))
    wait(1.2)
    check(squares()[6] == ('Ins 20', '-2.0dB'), 'E then the fader square shows the selected track again %r' % (squares()[6],))
    check(squares()[0][0] == 'Ins 17' and squares()[0][1].endswith('dB'), 'E 1 s after knob 1: square 1 is back to its dB %r' % (squares()[0],))
    note(0x19, 127)
    note(0x19, 0)
    wait(0.2)
    sq = squares()
    check(S.NanoStrip == 1 and sq[1][0] == 'Ins 18' and sq[1][1].endswith('dB') and sq[6][0] == 'Ins 23' and sq[6][1].endswith('dB'), 'E fader moved to strip 2 (|< >|): square 2 = selected track, square 7 = its own channel %r' % ([sq[1], sq[6]],))
    S.OnMidiMsg(Ev(0xE8, 0, 100))
    wait(0.1)
    sq = squares()
    check(sq[1][0] == 'MASTER' and sq[0] == ('Ins 17', sq[0][1]) and sq[2][0] == 'Ins 19', 'E master fader: MASTER only in the fader square %r' % (sq[:3],))
    wait(1.2)
    tap(0x2A)
    wait(0.1)
    check(all(s == ('SENDS', 'PAGINA') for s in squares()), 'E Sends page button: PAGINA on all squares %r' % (squares()[0],))
    wait(1.5)
    sq = squares()
    check(sq[0] == ('Ins 17', '-3.9dB') and sq[1][0] == 'Ins 18', 'E Sends page: each square shows its channel and its dB %r' % (sq[:2],))
    tap(0x28)
    wait(1.5)
    for sel, first, label in ((9, 9, 'track 9 -> group 9-16'), (16, 9, 'track 16 stays in 9-16'), (0, 1, 'master goes to the first group'), (8, 1, 'track 8 -> group 1-8'), (20, 17, 'track 20 -> group 17-24')):
        state['sel'] = sel
        S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
        wait(0.2)
        sq = squares()
        check(S.FirstTrackT[S.FirstTrack] == first and sq[0][0] == 'Ins %d' % first, 'E bank follows the selection: %s %r' % (label, sq[0]))
    check(not S.NanoErr, 'E no screen errors reported')
    S.OnDeInit()
    check(all(s == ('', '') for s in squares()), 'E script stops -> every square cleared')

# F. round 9: resting finger, take-over after a track change, Shift F-keys, Shift+Solo, quick Undo, Marker/Free, menus, clock
if getattr(nano, 'NanoScreen', False) and hasattr(nano, 'NanoFaderDeadband'):
    specF = importlib.util.spec_from_file_location('nanoF', sys.argv[1])
    nanoF = importlib.util.module_from_spec(specF)
    specF.loader.exec_module(nanoF)
    nanoF.time = clock
    nanoF.NanoSelBlink = 0
    nanoF.NanoSelMark = False
    S = nanoF.MackieCU
    mixer._over['automateEvent'] = automateEvent
    mixer._over['getAutoSmoothEventValue'] = lambda eid: round(state['vol'].get(eid, 0.5) * 12800)
    device._over['midiOutSysex'] = lcd_sysex
    state['sel'] = 20
    state['vol'][vid20] = 0.8
    S.OnInit()
    check(screen() == ('FL', 'LISTO'), 'F OnInit draws at once (FL / LISTO before any OnIdle) %r' % (screen(),))
    S.OnRefresh(0xFFFF)
    wait(2.5)
    lv = min(range(0, 1001), key=lambda k: abs(S.AlphaTrack_LevelToSlider(round(k / 1000 * midi.FromMIDI_Max)) - 8800)) / 1000
    state['vol'][vid20] = lv  # track 20 sits where the finger will rest, as after the motor moved there
    S.OnDirtyMixerTrack(20)
    S.OnRefresh(midi.HW_Dirty_Mixer_Controls)
    wait(0.2)
    note(0x68, 127)  # finger on the fader (strip 1)
    calls.clear()
    for v in (8800, 8830, 8790, 8815, 8805, 8820):  # a resting finger: within +-48 of the first position
        S.OnMidiMsg(Ev(0xE0, v & 0x7F, v >> 7))
        wait(0.06)
    autos = [a for n, a in calls if n == 'mixer.automateEvent']
    check(len(autos) == 1, 'F resting finger: the first position is taken, the jitter is ignored (%d automations)' % len(autos))
    calls.clear()
    for v in (8784, 8848, 8752, 8816, 8768, 8832, 8752, 8800, 8848, 8760):  # the real log's resting spread (96 wide)
        S.OnMidiMsg(Ev(0xE0, v & 0x7F, v >> 7))
        wait(0.06)
    autos = [a for n, a in calls if n == 'mixer.automateEvent']
    check(len(autos) <= 1, "F the real log's resting jitter (96 wide) is ignored too (%d automations)" % len(autos))
    calls.clear()
    for v in range(8800, 8000, -40):  # a slow real move down, 40 units per event
        S.OnMidiMsg(Ev(0xE0, v & 0x7F, v >> 7))
        wait(0.03)
    autos = [a for n, a in calls if n == 'mixer.automateEvent']
    check(len(autos) >= 8, 'F a slow real move still moves the volume (%d automations for 20 events)' % len(autos))
    tap(0x10)
    for v in (8810, 8795, 8825):
        S.OnMidiMsg(Ev(0xE0, v & 0x7F, v >> 7))
        wait(0.1)
    wait(0.2)
    check(screen()[0] == 'MUTE', 'F a confirmation stays while the finger rests on the fader %r' % (screen(),))
    tap(0x10)
    wait(1.8)
    vid25 = 25 * 1000 + midi.REC_Mixer_Vol
    state['vol'][vid25] = 0.3
    state['sel'] = 25  # the selected track changes (wheel, mouse, |< >|) while the finger rests
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    wait(0.1)
    calls.clear()
    for v in (8790, 8830, 8800, 8700, 8900):
        S.OnMidiMsg(Ev(0xE0, v & 0x7F, v >> 7))
        wait(0.06)
    autos = [a for n, a in calls if n == 'mixer.automateEvent']
    check(not autos and abs(state['vol'][vid25] - 0.3) < 1e-9, 'F track changed under a resting finger: the new track keeps its volume (%d automations)' % len(autos))
    tgt = S.AlphaTrack_LevelToSlider(getEventValue(vid25))
    S.OnMidiMsg(Ev(0xE0, (tgt + 60) & 0x7F, (tgt + 60) >> 7))
    wait(0.06)
    autos = [a for n, a in calls if n == 'mixer.automateEvent']
    check(len(autos) == 1, 'F the fader reaches the new level: it takes over (%d automations)' % len(autos))
    vid26 = 26 * 1000 + midi.REC_Mixer_Vol
    state['vol'][vid26] = 0.25
    state['sel'] = 26  # the selection changes and FL is late with OnRefresh: the finger keeps resting
    calls.clear()
    for v in (tgt + 60, tgt + 120, tgt, tgt + 90):
        S.OnMidiMsg(Ev(0xE0, v & 0x7F, v >> 7))
        wait(0.06)
    autos = [a for n, a in calls if n == 'mixer.automateEvent']
    check(not autos and abs(state['vol'][vid26] - 0.25) < 1e-9, 'F selection changed before FL refreshed: the new track keeps its volume (%d automations)' % len(autos))
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    note(0x68, 0)
    calls.clear()
    note(0x54, 127)  # Shift + yellow 7, Shift released first
    note(0x3C, 127)
    note(0x54, 0)
    note(0x3C, 0)
    wait(0.3)
    gts = [a for n, a in calls if n == 'transport.globalTransport']
    check(not any(a[0] == midi.FPT_UndoUp for a in gts) and [a[1] for a in gts if a[0] == midi.FPT_F1 + 6] == [2, 0], 'F Shift + yellow 7, Shift released first: F7 down and up, no Undo %r' % (gts,))
    calls.clear()
    note(0x54, 127)
    tap(0x08)
    note(0x54, 0)
    wait(0.3)
    check(any(n == 'mixer.soloTrack' for n, a in calls) and not S.NanoErr, 'F Shift + Solo: solos (no NameError)')
    wait(1.5)
    note(0x3C, 127)
    wait(0.15)
    check(screen()[0] != 'UNDO', 'F quick Undo press: no UNDO view in the first 0.3 s %r' % (screen(),))
    note(0x3C, 0)
    wait(0.3)
    check(screen()[0] == 'UNDO', 'F quick Undo tap: then UNDO and its level %r' % (screen(),))
    wait(1.8)
    note(0x3C, 127)
    wait(0.5)
    check(screen()[0] == 'UNDO', 'F holding Undo: the UNDO view comes up after 0.3 s %r' % (screen(),))
    note(0x3C, 0)
    wait(1.8)
    tap(0x48)  # Marker mode: every wheel click shows FL's text in the mode view, no alternating
    wait(1.5)
    cc(0x3C, 1)
    wait(0.1)
    a1 = screen()
    wait(1.4)
    a2 = screen()
    check(a1 == a2 == ('MARKER', 'hint'), 'F Marker mode: the last jump stays in the view %r %r' % (a1, a2))
    tap(0x48)
    wait(1.5)
    tap(0x42)  # Free 1: wheel clicks show no message
    wait(1.5)
    cc(0x3C, 1)
    wait(0.1)
    check(screen() == ('FREE 1', 'ON'), 'F Free mode wheel click: the view stays FREE 1 / ON %r' % (screen(),))
    tap(0x42)
    wait(1.5)
    base = screen()
    S.OnSendTempMsg('', 500)
    wait(0.1)
    check(screen() == base, 'F an empty FL text does not blank the screen %r' % (screen(),))
    ui._over['isInPopupMenu'] = lambda: 1
    S.OnSendTempMsg('Menu - View ~', 1000)
    wait(2.0)
    check(screen() == ('Menu', 'View'), "F FL's menu hint stays while the menu is open %r" % (screen(),))
    ui._over['isInPopupMenu'] = lambda: 0
    wait(0.6)
    check(screen() == base, 'F the menu closed: back to the normal view %r' % (screen(),))
    clock.t -= 30  # the PC clock goes back
    tap(0x57)
    wait(0.3)
    check(screen()[0] == 'METRO', 'F the clock went back: the screen still draws %r' % (screen(),))
    clock.t += 30
    wait(1.0)
    calls.clear()
    ui._over['getHintValue'] = lambda v, m: (calls.append(('ui.getHintValue', (v, m))), '%d%%' % round(v * 100 / m))[1]
    tap(0x2D)  # Free page: fader text on the 0..65536 scale
    S.OnMidiMsg(Ev(0xE0, 0, 64))
    wait(0.1)
    check(any(n == 'ui.getHintValue' and a[1] == 65536 for n, a in calls) and screen()[1] == '50%', 'F Free page fader text uses the 0..65536 scale %r' % (screen(),))
    tap(0x28)
    wait(1.5)
    sysex = [0]
    lcd_orig = device._over['midiOutSysex']
    device._over['midiOutSysex'] = lambda b: (sysex.__setitem__(0, sysex[0] + 1), lcd_orig(b))
    nanoF.NanoSelMark = True  # round 16 default: a steady mark
    wait(0.5)
    s = S.NanoSelSquare()
    name = nanoF.NanoAbbrev(nanoF.mixer.getTrackName(nano.mixer.trackNumber()))
    sysex[0] = 0
    seen = set()
    for _ in range(20):
        wait(0.1)
        seen.add(raw_top(s))
    framed = '>' + nanoF.NanoAbbrev(nanoF.mixer.getTrackName(nano.mixer.trackNumber()), 5) + '<'
    check(seen == {framed.ljust(7)} and sysex[0] == 0, 'F steady mark: >name< on the selected square, no screen rewrites while nothing changes (they made the red digits flicker) %r %d' % (seen, sysex[0]))
    nanoF.NanoSelBlink = 0.5
    sysex[0] = 0
    name = nanoF.NanoAbbrev(nanoF.mixer.getTrackName(nano.mixer.trackNumber()))
    seen, others, letters, marks = set(), set(), set(), set()
    for _ in range(14):
        wait(0.1)
        sq = squares()
        seen.add(sq[s][0])
        letters.add(raw_top(s)[1:])
        marks.add(raw_top(s)[0])
        others.add(tuple(sq[k] for k in range(8) if k not in (s, S.NanoStrip)))
    check(sysex[0] > 0, 'F the optional blink rewrites the screen (why it is off by default) %d' % sysex[0])
    check(s >= 0 and seen == {name, framed} and len(others) == 1, 'F the selected track square blinks %r / %r, the others stay still (%d)' % (seen, name, len(others)))
    check(marks == {' ', '>'} and all(l[0] == name[0] for l in letters), 'F the name starts in column 2 with or without the frame %r %r' % (letters, marks))
    check(all(raw_top(k).startswith(' ') for k in range(8) if k != s), 'F every other square keeps column 1 blank %r' % ([raw_top(k) for k in range(8)],))
    S.OnSendTempMsg('Metronome on', 1500)
    wait(0.1)
    check(squares()[s][0] == squares()[0][0], 'F a full-screen message does not blink %r' % (squares()[s],))
    nanoF.NanoSelBlink = 0
    nanoF.NanoSelMark = False
    device._over['midiOutSysex'] = lcd_orig
    wait(2.0)
    check(not S.NanoErr, 'F no screen errors reported')
    S.OnDeInit()


# G. round 15: with no wheel mode and the Playlist focused, the wheel jumps along the Playlist's magnet grid
if hasattr(nano, 'NanoJogSnap'):
    specG = importlib.util.spec_from_file_location('nanoG', sys.argv[1])
    nanoG = importlib.util.module_from_spec(specG)
    specG.loader.exec_module(nanoG)
    nanoG.time = clock
    nanoG.NanoSelBlink = 0
    nanoG.NanoSelMark = False
    S = nanoG.MackieCU
    toggles['loopmode'] = midi.SM_Song  # the magnet wheel works in Song mode
    focus = {'pl': 1}
    ui._over['getFocused'] = lambda w: focus['pl'] if w == midi.widPlaylist else 0
    S.OnInit()
    S.OnRefresh(0xFFFF)
    wait(2.5)

    def jog(n):
        calls.clear()
        cc(0x3C, n if n > 0 else 0x40 - n)
        return [c for c in calls if c[0] == 'transport.globalTransport' and c[1][0] in (midi.FPT_Jog, midi.FPT_Jog2)]

    state['grid'] = 96; state['pos'] = 0  # magnet Beat
    fl = jog(1)
    check(state['pos'] == 96 and not fl, 'G magnet Beat: one wheel message = one beat, FL jog not used %r' % (state['pos'],))
    jog(5)
    check(state['pos'] == 192, 'G a normal turn (5 clicks) moves one beat %r' % (state['pos'],))
    jog(7)
    check(state['pos'] == 384, 'G a fast turn (7 clicks) moves 2 beats %r' % (state['pos'],))
    jog(9)
    check(state['pos'] == 672, 'G an aggressive turn (9 clicks) moves 3 beats %r' % (state['pos'],))
    jog(-1)
    check(state['pos'] == 576, 'G back one line %r' % (state['pos'],))
    state['pos'] = 96
    jog(3)
    check(state['pos'] == 192, 'G a normal turn (3 clicks in one message) still moves one line %r' % (state['pos'],))
    state['pos'] = 96
    jog(-9)
    check(state['pos'] == 0, 'G a fast turn back stops at the start %r' % (state['pos'],))
    state['pos'] = 96
    jog(1)
    state['pos'] = 50
    jog(1)
    check(state['pos'] == 96, 'G from between two beats, forward goes to the next beat %r' % (state['pos'],))
    state['pos'] = 50
    jog(-1)
    check(state['pos'] == 0, 'G from between two beats, back goes to the previous beat %r' % (state['pos'],))
    state['pos'] = 140
    jog(-1)
    check(state['pos'] == 96, 'G from just after a beat (140), back goes to that beat %r' % (state['pos'],))
    jog(-1); jog(-1)
    check(state['pos'] == 0, 'G never before the start %r' % (state['pos'],))
    for grid, name in ((384, 'Bar'), (24, 'Step'), (48, '1/2 beat'), (32, '1/3 beat'), (12, '1/2 step'), (4, '1/6 step')):
        state['grid'] = grid; state['pos'] = 0
        jog(1)
        first = state['pos']
        jog(1)
        check(first == grid and state['pos'] == 2 * grid, 'G magnet %s: each message = %d ticks %r' % (name, grid, (first, state['pos'])))
    state['grid'] = 1; state['pos'] = 100  # magnet (none): no rounding
    jog(1)
    check(state['pos'] == 101, 'G magnet (none): one tick %r' % (state['pos'],))
    jog(-1)
    check(state['pos'] == 100, 'G magnet (none): one tick back %r' % (state['pos'],))
    focus['pl'] = 0; state['grid'] = 96; state['pos'] = 100
    fl = jog(1)
    check(state['pos'] == 100 and fl, 'G outside the Playlist (mixer, plugins): the FL jog as before %r' % (fl,))
    focus['pl'] = 1
    note(0x54, 127)
    fl = jog(1)
    note(0x54, 0)
    check(state['pos'] == 100 and fl, 'G Shift + wheel: the FL jog as before %r' % (fl,))
    tap(0x3F)  # Mixer mode on
    jog(1)
    check(state['pos'] == 100 and not any(c[0] == 'transport.setSongPos' for c in calls), 'G a wheel mode (Mixer) does not move the song position %r' % (calls[:3],))
    tap(0x3F)
    check(not getattr(S, 'NanoSnapErr', False), 'G no wheel errors reported')
    ui._over['getFocused'] = lambda w: 0
    S.OnDeInit()


# H. round 19: fixes from the 2026-12-02 review
if hasattr(nano, 'NanoAbbrevNum'):
    specH = importlib.util.spec_from_file_location('nanoH', sys.argv[1])
    nanoH = importlib.util.module_from_spec(specH)
    specH.loader.exec_module(nanoH)
    nanoH.time = clock
    S = nanoH.MackieCU
    state['sel'] = 20
    S.OnInit()
    S.OnRefresh(0xFFFF)
    wait(2.5)
    # names keep their number
    got = [(n, nanoH.NanoAbbrevNum(n, 6), nanoH.NanoAbbrevNum(n, 5)) for n in ('Insert 100', 'Insert 101', 'Insert 12', 'Vocals 12', 'Vocal')]
    check(got == [('Insert 100', 'Ins100', 'In100'), ('Insert 101', 'Ins101', 'In101'), ('Insert 12', 'Ins 12', 'Ins12'), ('Vocals 12', 'Vcls12', 'Vcl12'), ('Vocal', 'Vocal', 'Vocal')], 'H names keep their number %r' % (got,))
    # Undo pressed, Shift pressed, Undo released, Shift released: Undo is released as Undo
    calls.clear()
    note(0x3C, 127); note(0x54, 127); note(0x3C, 0); note(0x54, 0)
    wait(0.3)
    gt = [c[1][:2] for c in calls if c[0] == 'transport.globalTransport']
    check(S.JogSource == 0 and (midi.FPT_UndoUp, 1) in gt and not any(c[0] == midi.FPT_F7 for c in gt), 'H Undo released while Shift is held is still an Undo (no stuck wheel mode) %r' % (gt,))
    # Shift + Cut pressed, Shift released, Cut released: F1 released
    calls.clear()
    note(0x54, 127); note(0x36, 127); note(0x54, 0); note(0x36, 0)
    gt = [c[1][:2] for c in calls if c[0] == 'transport.globalTransport']
    check((midi.FPT_F1, 2) in gt and (midi.FPT_F1, 0) in gt, 'H Shift + yellow key, Shift up first: the F key gets its release %r' % (gt,))
    # >> pressed, Shift pressed, >> released: fast-forward is released
    calls.clear()
    note(0x5C, 127); note(0x54, 127); note(0x5C, 0); note(0x54, 0)
    gt = [c[1][:2] for c in calls if c[0] == 'transport.globalTransport' and c[1][0] == midi.FPT_FastForward]
    check(gt == [(midi.FPT_FastForward, 2), (midi.FPT_FastForward, 0)], 'H >> released after Shift went down: fast-forward stops %r' % (gt,))
    calls.clear()
    note(0x54, 127); note(0x5C, 127); note(0x54, 0); note(0x5C, 0)
    sp = [c[1] for c in calls if c[0] == 'transport.setPlaybackSpeed']
    check(sp == [(2,), (1,)], 'H Shift + >> released after Shift went up: speed back to 1 %r' % (sp,))
    # 8>> then a selection refresh with the same selection: the bank stays
    state['sel'] = 3
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    wait(0.2)
    tap(0x2F)
    first = S.FirstTrackT[S.FirstTrack]
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    wait(0.2)
    check(first == 9 and S.FirstTrackT[S.FirstTrack] == 9, 'H 8>> survives a selection refresh with the same selection %r' % ((first, S.FirstTrackT[S.FirstTrack]),))
    # last group: ends on the last track, no wrap onto Master
    state['sel'] = 29
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    wait(0.2)
    cols = [S.ColT[k].TrackNum for k in range(8)]
    wait(1.6)
    sq = squares()
    check(S.FirstTrackT[S.FirstTrack] == 25 and all(sq[k] == ('', '') for k in (5, 6, 7)), 'H last group 25-32: squares past track 29 are empty %r' % (sq[4:],))
    # back from the Free page: the selected track's group again
    tap(0x2D)
    state['sel'] = 5
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    tap(0x28)
    wait(0.2)
    cols = [S.ColT[k].TrackNum for k in range(8)]
    check(cols == list(range(1, 9)) and S.NanoSelSquare() == 4, 'H back from Free: the group holds the selected track %r' % (cols,))
    # Playlist-magnet wheel: not while playing
    ui._over['getFocused'] = lambda w: 1 if w == midi.widPlaylist else 0
    transport._over['isPlaying'] = lambda: 1
    state['pos'] = 100; state['grid'] = 96
    calls.clear()
    cc(0x3C, 1)
    check(not any(c[0] == 'transport.setSongPos' for c in calls) and any(c[0] == 'transport.globalTransport' and c[1][0] == midi.FPT_Jog for c in calls), 'H magnet wheel while playing: FL jog, no probing %r' % (calls[:2],))
    transport._over['isPlaying'] = lambda: 0
    toggles['loopmode'] = midi.SM_Pat
    calls.clear()
    cc(0x3C, 1)
    check(not any(c[0] == 'transport.setSongPos' for c in calls), 'H magnet wheel in Pattern mode: FL jog, no probing %r' % (calls[:2],))
    toggles['loopmode'] = midi.SM_Song
    ui._over['getFocused'] = lambda w: 0
    # wheel-mode light goes off when the script stops
    tap(0x3F)
    calls.clear()
    S.OnDeInit()
    off = [c for c in calls if c[0] == 'device.midiOutMsg' and ((c[1][0] >> 8) & 0x7F) == 0x3F and ((c[1][0] >> 16) & 0x7F) == 0]
    check(len(off) >= 1, 'H Mixer light off when the script stops %r' % (len(off),))


# I. round 20: the fader never writes a stale position, and goes to the track's level when the finger lets go
if hasattr(nano, 'NanoFaderStale'):
    specI = importlib.util.spec_from_file_location('nanoI', sys.argv[1])
    nanoI = importlib.util.module_from_spec(specI)
    specI.loader.exec_module(nanoI)
    nanoI.time = clock
    S = nanoI.MackieCU
    mixer._over['automateEvent'] = automateEvent
    state['sel'] = 12
    for k in (12, 13):
        state['vol'][k * 1000 + midi.REC_Mixer_Vol] = 0.8 if k == 12 else 0.3
    S.OnInit()
    S.OnRefresh(0xFFFF)
    wait(2.5)
    note(0x68 + 3, 127); note(0x68 + 3, 0)  # learn strip 4
    wait(0.3)
    lvl12 = pb_out(3)
    def pb(v):
        S.OnMidiMsg(Ev(0xE3, v & 0x7F, v >> 7))
    # finger rests on track 12, the selection moves to 13 under it, the finger lets go
    note(0x6B, 127)
    pb(lvl12)
    state['sel'] = 13
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    wait(0.2)
    lvl13 = pb_out(3)
    calls.clear()
    note(0x6B, 0)
    sent = [a[0] for n, a in calls if n in ('device.midiOutMsg', 'device.midiOutNewMsg') and (a[0] & 0xFF) == 0xE3]
    check(sent and (((sent[-1] >> 8) & 0x7F) | (((sent[-1] >> 16) & 0x7F) << 7)) == lvl13, 'I finger lets go: the motor is sent the selected track level again %r' % (sent,))
    # the motor did not move (fader still at track 12's level): the next touch writes nothing
    calls.clear()
    note(0x6B, 127)
    for d in (0, 20, -20, 30):
        pb(lvl12 + d)
    autos = [a for n, a in calls if n == 'mixer.automateEvent']
    check(not autos and abs(state['vol'][13 * 1000 + midi.REC_Mixer_Vol] - 0.3) < 1e-6, 'I a touch far from the track level writes nothing (no stale volume) %r' % (autos,))
    # moving through the track's level takes it over
    step = -60 if lvl12 > lvl13 else 60
    v = lvl12
    while (v - lvl13) * step < 0:
        v += step
        pb(v)
    pb(v + step)
    autos = [a for n, a in calls if n == 'mixer.automateEvent']
    check(len(autos) >= 1, 'I crossing the track level takes the fader over %r' % (len(autos),))
    note(0x6B, 0)
    wait(0.3)
    # a normal grab where the motor put the fader, moving fast (300 per event): written at once
    base = pb_out(3) or (v + step)
    calls.clear()
    note(0x6B, 127)
    for k in range(1, 6):
        pb(min(16383, base + 300 * k))
    autos = [a for n, a in calls if n == 'mixer.automateEvent']
    check(len(autos) >= 4, 'I a fast normal move is written at once (%d automations)' % len(autos))
    note(0x6B, 0)
    S.OnDeInit()


# J. round 21: Mute / Solo / Rec act on the selected track on every page (EQ and Flip too); transport REC records on the Free page
if hasattr(nano.MackieCU if hasattr(nano, 'MackieCU') else nano, 'NanoButtonTrack') or 'NanoButtonTrack' in open(sys.argv[1], encoding='utf-8').read():
    specJ = importlib.util.spec_from_file_location('nanoJ', sys.argv[1])
    nanoJ = importlib.util.module_from_spec(specJ)
    specJ.loader.exec_module(nanoJ)
    nanoJ.time = clock
    S = nanoJ.MackieCU
    state['sel'] = 13
    S.OnInit()
    S.OnRefresh(0xFFFF)
    wait(2.5)
    for page, name in ((0x2C, 'EQ'), (0x28, 'Pan')):
        tap(page)
        wait(0.2)
        calls.clear()
        tap(0x13); tap(0x0B); tap(0x03)  # Mute, Solo, Rec of strip 4
        got = [(n, a[0]) for n, a in calls if n in ('mixer.enableTrack', 'mixer.soloTrack', 'mixer.armTrack')]
        check(got == [('mixer.enableTrack', 13), ('mixer.soloTrack', 13), ('mixer.armTrack', 13)], 'J %s page: Mute/Solo/Rec act on the selected track %r' % (name, got))
    tap(0x32)  # Flip on
    wait(0.2)
    calls.clear()
    tap(0x13); tap(0x03)
    got = [(n, a[0]) for n, a in calls if n in ('mixer.enableTrack', 'mixer.armTrack')]
    check(got == [('mixer.enableTrack', 13), ('mixer.armTrack', 13)], 'J Flip: Mute/Rec act on the selected track %r' % (got,))
    tap(0x32)  # Flip off
    tap(0x2D)  # Free page
    wait(0.2)
    calls.clear()
    tap(0x5F)  # transport record
    gt = [c[1][:2] for c in calls if c[0] == 'transport.globalTransport']
    check((midi.FPT_Record, 2) in gt, 'J Free page: the transport REC key still records %r' % (gt,))
    tap(0x28)
    S.OnDeInit()


# K. round 22: aligned groups, <<8 / 8>> between them, the Master's frame
if 'NanoPastEnd' in open(sys.argv[1], encoding='utf-8').read():
    specK = importlib.util.spec_from_file_location('nanoK', sys.argv[1])
    nanoK = importlib.util.module_from_spec(specK)
    specK.loader.exec_module(nanoK)
    nanoK.time = clock
    S = nanoK.MackieCU
    state['sel'] = 20
    S.OnInit()
    S.OnRefresh(0xFFFF)
    wait(2.5)
    firsts = []
    for _ in range(5):
        tap(0x2F)
        firsts.append(S.FirstTrackT[S.FirstTrack])
    check(firsts == [25, 1, 9, 17, 25], 'K 8>> steps 1-8, 9-16... and wraps from the last group to 1-8 %r' % (firsts,))
    tap(0x2F)  # 1-8
    tap(0x2E)
    check(S.FirstTrackT[S.FirstTrack] == 25, 'K <<8 from 1-8 goes to the last group %r' % (S.FirstTrackT[S.FirstTrack],))
    calls.clear()
    cc(0x10 + 6, 1)  # knob 7 = track 31, past the last track (29)
    check(not any(n == 'mixer.automateEvent' for n, a in calls), 'K a knob past the last track does nothing')
    # the Master is selected, fader strip not known yet: square 1 shows it framed
    state['sel'] = 0
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    wait(0.3)
    check(S.NanoStrip < 0 and raw_top(0).startswith('>') and raw_top(0)[1:6] == 'Mastr', 'K Master selected before touching the fader: square 1 shows >Mastr< %r' % (raw_top(0),))
    # the fader is touched on strip 4: its square shows the Master framed
    note(0x68 + 3, 127); note(0x68 + 3, 0)
    wait(0.3)
    check(raw_top(0).startswith('>Mastr<') and raw_top(3).startswith(' Master') and S.FirstTrackT[S.FirstTrack] == 1, 'K Master selected: group 1-8, square 1 = >Mastr<, the fader square shows Master %r' % ((raw_top(0), raw_top(3)),))
    state['sel'] = 1
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    wait(0.3)
    check(raw_top(0).startswith('>Ins 1<') and S.FirstTrackT[S.FirstTrack] == 1, 'K forward from the Master to track 1: square 1 is track 1 again, framed %r' % (raw_top(0),))
    state['sel'] = 0
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    state['sel'] = 29
    S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    wait(0.3)
    check(S.FirstTrackT[S.FirstTrack] == 25, 'K back from the Master to the last track: the last group %r' % (S.FirstTrackT[S.FirstTrack],))
    S.OnDeInit()


# L. round 23: Mixer wheel mode steps over FL's fake selection (501) between the last track and the Master
if 'NanoMixJog' in open(sys.argv[1], encoding='utf-8').read():
    specL = importlib.util.spec_from_file_location('nanoL', sys.argv[1])
    nanoL = importlib.util.module_from_spec(specL)
    specL.loader.exec_module(nanoL)
    nanoL.time = clock
    S = nanoL.MackieCU
    order = list(range(0, 30)) + [501]  # FL: ... 28, 29, 501, 0, 1 ...

    def fl_select(index, step):
        calls.append(('device.baseTrackSelect', (index, step)))
        if index == 1 and step != 0:
            i = order.index(state['sel']) if state['sel'] in order else 0
            state['sel'] = order[(i + (1 if step > 0 else -1)) % len(order)]
            S.OnRefresh(midi.HW_Dirty_Mixer_Sel)
    device._over['baseTrackSelect'] = fl_select
    state['sel'] = 29
    S.OnInit()
    S.OnRefresh(0xFFFF)
    wait(2.5)
    tap(0x3F)  # Mixer mode
    cc(0x3C, 1)
    wait(0.2)
    check(state['sel'] == 0, 'L wheel forward from the last track goes on to the Master (no fake 501) %r' % (state['sel'],))
    cc(0x3C, 0x41)
    wait(0.2)
    check(state['sel'] == 29, 'L wheel back from the Master goes to the last track %r' % (state['sel'],))
    tap(0x3F)
    device._over['baseTrackSelect'] = base_track_select
    S.OnDeInit()


# M. round 27: a fast wheel turn in Mixer mode moves at most NanoWheelMaxStep tracks per step
if 'NanoWheelMaxStep' in open(sys.argv[1], encoding='utf-8').read():
    specM = importlib.util.spec_from_file_location('nanoM', sys.argv[1])
    nanoM = importlib.util.module_from_spec(specM)
    specM.loader.exec_module(nanoM)
    nanoM.time = clock
    S = nanoM.MackieCU
    state['sel'] = 5
    S.OnInit()
    S.OnRefresh(0xFFFF)
    wait(2.5)
    tap(0x3F)  # Mixer mode
    calls.clear()
    cc(0x3C, 7)  # a fast turn: 7 clicks in one message
    steps = [a[1] for n, a in calls if n == 'device.baseTrackSelect']
    check(steps == [1], 'M fast wheel in Mixer mode: still 1 track per step %r' % (steps,))
    calls.clear()
    cc(0x3C, 0x40 + 7)
    steps = [a[1] for n, a in calls if n == 'device.baseTrackSelect']
    check(steps == [-1], 'M fast wheel back: 1 track back %r' % (steps,))
    calls.clear()
    cc(0x3C, 1)
    steps = [a[1] for n, a in calls if n == 'device.baseTrackSelect']
    check(steps == [1], 'M slow wheel: 1 track %r' % (steps,))
    tap(0x3F)
    S.OnDeInit()


# N. round 29: wheel with no mode and FL's Mixer window focused: one track per wheel step
if 'widMixer): # Nano Air: Mixer window focused' in open(sys.argv[1], encoding='utf-8').read():
    specN = importlib.util.spec_from_file_location('nanoN', sys.argv[1])
    nanoN = importlib.util.module_from_spec(specN)
    specN.loader.exec_module(nanoN)
    nanoN.time = clock
    S = nanoN.MackieCU
    S.OnInit()
    S.OnRefresh(0xFFFF)
    wait(2.5)
    ui._over['getFocused'] = lambda w: 1 if w == midi.widMixer else 0
    calls.clear()
    cc(0x3C, 7)
    gt = [c[1][:2] for c in calls if c[0] == 'transport.globalTransport' and c[1][0] == midi.FPT_Jog]
    check(gt == [(midi.FPT_Jog, 1)], 'N Mixer window focused, fast wheel: one track (not 7) %r' % (gt,))
    calls.clear()
    cc(0x3C, 0x40 + 9)
    gt = [c[1][:2] for c in calls if c[0] == 'transport.globalTransport' and c[1][0] == midi.FPT_Jog]
    check(gt == [(midi.FPT_Jog, -1)], 'N Mixer window focused, fast wheel back: one track back %r' % (gt,))
    ui._over['getFocused'] = lambda w: 1 if w == midi.widBrowser else 0
    calls.clear()
    cc(0x3C, 7)
    gt = [c[1][:2] for c in calls if c[0] == 'transport.globalTransport' and c[1][0] == midi.FPT_Jog]
    check(gt == [(midi.FPT_Jog, 7)], 'N other windows (Browser): FL jog as before %r' % (gt,))
    ui._over['getFocused'] = lambda w: 0
    S.OnDeInit()

# O. 2026-12-14: an empty Playlist (song length 0, getSongPos always 0): the magnet wheel must still move on
if hasattr(nano, 'NanoJogSnap'):
    specO = importlib.util.spec_from_file_location('nanoO', sys.argv[1])
    nanoO = importlib.util.module_from_spec(specO)
    specO.loader.exec_module(nanoO)
    nanoO.time = clock
    nanoO.NanoSelBlink = 0
    nanoO.NanoSelMark = False
    S = nanoO.MackieCU
    toggles['loopmode'] = midi.SM_Song
    ui._over['getFocused'] = lambda w: 1 if w == midi.widPlaylist else 0
    S.OnInit()
    S.OnRefresh(0xFFFF)
    wait(2.5)

    def jogO(n):
        calls.clear()
        cc(0x3C, n if n > 0 else 0x40 - n)

    state['songlen0'] = True
    state['grid'] = 384; state['pos'] = 768  # the values measured in FL 2025 with an empty project
    jogO(1)
    check(state['pos'] == 1152, 'O empty Playlist: from 768 one message forward goes to 1152 %r' % (state['pos'],))
    jogO(1)
    check(state['pos'] == 1536, 'O empty Playlist: and on to 1536 (not back near the start) %r' % (state['pos'],))
    jogO(7)
    check(state['pos'] == 2304, 'O empty Playlist: a fast turn (7 clicks) moves 2 lines %r' % (state['pos'],))
    jogO(-1)
    check(state['pos'] == 1920, 'O empty Playlist: one line back %r' % (state['pos'],))
    state['pos'] = 0
    jogO(-1)
    check(state['pos'] == 0, 'O empty Playlist: never before the start %r' % (state['pos'],))
    check(not getattr(S, 'NanoSnapErr', False), 'O no wheel errors reported')
    state['songlen0'] = False
    ui._over['getFocused'] = lambda w: 0
    S.OnDeInit()

for _ in range(3):
    S.OnIdle()
print('\n%s' % ('ALL PASS' if fails == 0 else '%d FAILED' % fails))
sys.exit(1 if fails else 0)
