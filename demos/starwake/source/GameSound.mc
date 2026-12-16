import Toybox.Application;
import Toybox.Audio;
import Toybox.Lang;
import Toybox.System;
import Toybox.Timer;

enum SoundMode { SILENT, SCORE_ONLY, FX_ONLY }

class GameSound {
    private const GAP_MS = 500;
    private const GRID_TAIL_MS = 400;
    private const SCORE_MS = 96000;
    private const BEAT_MS = 375;
    private const PHRASE_MS = 32 * BEAT_MS;
    private static var readyAt as Number?;
    private static var lastClip as ResourceId?;
    private var clips as Dictionary<ResourceId, Audio.AudioResource> = {};
    private var available as Boolean = (Toybox has :Audio) && (Audio has :Output);
    var mode as SoundMode = SILENT;

    function initialize() {
        if (!available) { return; }
        try {
            var saved = Application.Storage.getValue("sound");
            if (saved instanceof Boolean && saved) {
                mode = SCORE_ONLY;
            } else if (saved instanceof String) {
                if (saved.equals("music")) { mode = SCORE_ONLY; }
                else if (saved.equals("fx")) { mode = FX_ONLY; }
            }
        } catch (e) {}
    }

    function cycle() as Void {
        select(mode == SILENT ? SCORE_ONLY : (mode == SCORE_ONLY ? FX_ONLY : SILENT));
    }

    function label() as String {
        return mode == SCORE_ONLY ? "MUSIC" : (mode == FX_ONLY ? "FX" : "OFF");
    }

    function select(next as SoundMode) as Void {
        if (!available) { return; }
        quiet();
        mode = next;
        try { Application.Storage.setValue("sound", mode == SILENT ? false : (mode == SCORE_ONLY ? "music" : "fx")); }
        catch (e) {}
        if (mode == FX_ONLY) { play(Rez.Audios.Enable); }
    }

    function supported() as Boolean { return available; }

    function ready() as Boolean { return cooldown() <= 0; }

    function intro(offset as Number) as Void {
        if (mode == SILENT || !ready()) { return; }
        startClip(mode == SCORE_ONLY ? Rez.Audios.PursuitMusic : Rez.Audios.PursuitFx, offset);
    }

    function flight(clock as Number) as Void {
        if (mode == SCORE_ONLY && playing == null && cooldown() <= 0) {
            startClip(Rez.Audios.RaceTheme, clock % SCORE_MS);
            playing = Rez.Audios.RaceTheme;
        }
    }

    function contact(result as Encounter) as Void {
        if (mode != FX_ONLY) { return; }
        if (result == STAR) { play(Rez.Audios.Pickup); }
        else if (result == RESCUE) { play(Rez.Audios.Repair); }
        else if (result == THORN) { play(Rez.Audios.Damage); }
        else if (result == BLOCKED) { play(Rez.Audios.Deflect); }
    }

    private function play(id as ResourceId) as Void {
        if (cooldown() <= 0) { startClip(id, 0); }
    }

    private function cooldown() as Number {
        var ready = readyAt;
        return ready == null ? 0 : ready - System.getTimer();
    }

    private function startClip(id as ResourceId, offset as Number) as Void {
        try {
            var clip = clips[id];
            if (clip == null) {
                clip = Application.loadResource(id) as Audio.AudioResource;
                clips[id] = clip;
            }
            if (lastClip == id) { Audio.Output.stop(); }
            Audio.Output.play(clip, offset);
            lastClip = id;
        } catch (e) {}
        var gap = id == Rez.Audios.RaceDetonation ? 740 : (id == Rez.Audios.RaceCrash ? 580 : GAP_MS);
        readyAt = System.getTimer() + gap;
    }

    private var musicAt as Number = 0;
    private var downbeat as Number = 0;
    private var gridPending as Boolean = false;
    private var sliding as Boolean = false;
    private var strainDue as Boolean = false;
    private var releaseUntil as Number = -1;
    private var pendingUntil as Number = 0;
    private var pending as ResourceId?;
    private var resultTimer as Timer.Timer?;
    private var resultClip as ResourceId?;
    private var playing as ResourceId?;
    private var musicEnd as Number = SCORE_MS;

    private function cancelResult() as Void {
        var timer = resultTimer;
        if (timer != null) { timer.stop(); }
        resultTimer = null;
        resultClip = null;
    }

    function playResult() as Void {
        var clip = resultClip;
        if (clip == null) { return; }
        var delay = cooldown();
        if (delay <= 0 && pending == Rez.Audios.RaceDetonation) {
            effect();
            delay = cooldown();
        }
        if (delay > 0) {
            var timer = new Timer.Timer();
            resultTimer = timer;
            timer.start(method(:playResult), delay < 50 ? 50 : delay, false);
        } else {
            startClip(clip, 0);
            resultTimer = null;
            resultClip = null;
        }
    }

    function quiet() as Void {
        cancelResult();
        playing = null;
        if (mode != SILENT) {
            try { Audio.Output.stop(); } catch (e) {}
        }
    }

    function begin(r as Race) as Void {
        if (mode == SILENT) { return; }
        cancelResult();
        pending = null;
        if (mode == SCORE_ONLY) {
            downbeat = -(r.kind == QUICK ? 8 : 12) * BEAT_MS;
            musicAt = r.elapsed;
            playing = null;
            race(r);
            return;
        }
        gridPending = r.mode == GRID;
        if (gridPending) { grid(r.elapsed); }
        sliding = false;
        strainDue = false;
        releaseUntil = -1;
    }

    private function grid(t as Number) as Void {
        if (cooldown() > 0) { return; }
        if (t < GRID_TAIL_MS) { startClip(Rez.Audios.RaceGrid, t + GRID_MS); }
        gridPending = false;
    }

    private function arrangement(r as Race) as ResourceId {
        var closing = r.longRun ? r.distance >= r.finishMetres - (r.finishMetres < 6400 ? r.finishMetres / 3 : LAP_METRES) : r.lap == 3;
        if (r.kind == DEATH_RACE || r.kind == ELIMINATOR) { closing = r.field.count <= 2; }
        else if (r.kind == ENDLESS) { closing = r.energy <= 25; }
        if (closing) { return Rez.Audios.RaceFinal; }
        if (r.draftMs > 0) { return Rez.Audios.RaceDraft; }
        if (r.place == 1) { return Rez.Audios.RaceLead; }
        return r.boostMs > 0 ? Rez.Audios.RaceBoost : Rez.Audios.RaceTheme;
    }

    private function musicCue(mix as ResourceId, slot as Number) as ResourceId {
        if (mix == Rez.Audios.RaceDraft) {
            return [Rez.Audios.RaceDraft12, Rez.Audios.RaceDraft24, Rez.Audios.RaceDraft36, Rez.Audios.RaceDraft48, Rez.Audios.RaceDraft60, Rez.Audios.RaceDraft72, Rez.Audios.RaceDraft84][slot - 1];
        }
        if (mix == Rez.Audios.RaceBoost) {
            return [Rez.Audios.RaceBoost12, Rez.Audios.RaceBoost24, Rez.Audios.RaceBoost36, Rez.Audios.RaceBoost48, Rez.Audios.RaceBoost60, Rez.Audios.RaceBoost72, Rez.Audios.RaceBoost84][slot - 1];
        }
        if (mix == Rez.Audios.RaceLead) {
            return [Rez.Audios.RaceLead12, Rez.Audios.RaceLead24, Rez.Audios.RaceLead36, Rez.Audios.RaceLead48, Rez.Audios.RaceLead60, Rez.Audios.RaceLead72, Rez.Audios.RaceLead84][slot - 1];
        }
        if (mix == Rez.Audios.RaceFinal) {
            return [Rez.Audios.RaceFinal12, Rez.Audios.RaceFinal24, Rez.Audios.RaceFinal36, Rez.Audios.RaceFinal48, Rez.Audios.RaceFinal60, Rez.Audios.RaceFinal72, Rez.Audios.RaceFinal84][slot - 1];
        }
        return [Rez.Audios.RaceTheme12, Rez.Audios.RaceTheme24, Rez.Audios.RaceTheme36, Rez.Audios.RaceTheme48, Rez.Audios.RaceTheme60, Rez.Audios.RaceTheme72, Rez.Audios.RaceTheme84][slot - 1];
    }

    private function score(mix as ResourceId, phase as Number) as Void {
        if (playing == null) {
            startClip(mix, phase);
            musicEnd = SCORE_MS;
        } else if (phase < PHRASE_MS) {
            startClip(mix, 0);
            musicEnd = SCORE_MS;
        } else if (playing != mix || phase >= musicEnd) {
            var slot = phase / PHRASE_MS;
            var transient = mix == Rez.Audios.RaceDraft || mix == Rez.Audios.RaceBoost;
            startClip(musicCue(mix, slot), 0);
            musicEnd = (slot + (transient ? 1 : 2)) * PHRASE_MS;
        }
        playing = mix;
    }

    private function queue(event as RaceEvent, time as Number) as Void {
        if (event == REGRIP) { releaseUntil = time + GAP_MS; return; }
        if (pending == Rez.Audios.RaceDetonation) { return; }
        if (event == KNOCKOUT) { pending = Rez.Audios.RaceDetonation; }
        else if (event == STRIKE) { pending = Rez.Audios.RaceStrike; }
        else if (event == IMPACT) { pending = Rez.Audios.RaceCrash; }
        else if (event == REPAIR) { pending = Rez.Audios.Repair; }
        else if (pending == null && (event == TURBO || event == SLIPSTREAM)) {
            pending = Rez.Audios.RaceThrust;
        } else { return; }
        pendingUntil = time + 240;
    }

    private function effect() as Void {
        var cue = pending;
        pending = null;
        if (cue == Rez.Audios.RaceDetonation) {
            startClip(Rez.Audios.RaceDetonation, 0);
        } else if (strainDue) {
            strainDue = false;
            startClip(Rez.Audios.RaceStrain, 0);
        } else if (releaseUntil >= 0) {
            releaseUntil = -1;
            startClip(Rez.Audios.RaceRelease, 0);
        } else if (cue != null) {
            startClip(cue, 0);
        }
    }

    function race(r as Race) as Void {
        if (mode == SILENT) { return; }
        var t = r.elapsed;
        if (r.mode == FINISH || r.mode == WRECK) {
            if (mode == SCORE_ONLY && r.mode == WRECK) { quiet(); return; }
            if (mode == FX_ONLY && r.event == KNOCKOUT) { pending = Rez.Audios.RaceDetonation; }
            resultClip = r.mode == WRECK ? Rez.Audios.RaceCrash :
                (mode == SCORE_ONLY ? Rez.Audios.RaceFinish : Rez.Audios.RaceThrust);
            playResult();
            return;
        }
        if (mode == FX_ONLY) {
            if (gridPending) { grid(t); }
            if (r.mode == GRID) { return; }
            if (pending != null && pending != Rez.Audios.RaceDetonation && t > pendingUntil) { pending = null; }
            if (t > releaseUntil) { releaseUntil = -1; }
            var drift = r.drift != 0 || r.event == BREAKAWAY;
            if (drift && !sliding && releaseUntil < 0) { strainDue = true; }
            if (!drift) { strainDue = false; }
            sliding = drift;
            if (r.event != COAST) { queue(r.event, t); }
            if ((pending != null || strainDue || releaseUntil >= 0) && cooldown() <= 0) { effect(); }
            return;
        }
        if (t < musicAt || cooldown() > 0) { return; }
        var phase = (t - downbeat) % SCORE_MS;
        if (phase < 0) { phase = 0; }
        if (playing == null && phase > SCORE_MS - GAP_MS) {
            downbeat = t;
            phase = 0;
        }
        var mix = arrangement(r);
        musicAt = t + PHRASE_MS - phase % PHRASE_MS;
        if (musicAt - t < GAP_MS) { musicAt += PHRASE_MS; }
        score(mix, phase);
    }
}
