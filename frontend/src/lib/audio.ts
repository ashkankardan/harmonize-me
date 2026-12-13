import * as Tone from 'tone'
import type { ChordOut, Note } from './types'

export const BPM = 90
const QUARTER = 60 / BPM // seconds per beat
const MEASURE = QUARTER * 4

let melodySynth: Tone.Synth | null = null
let chordSynth: Tone.PolySynth | null = null

// Two synths: a triangle wave for the melody and a quieter sine pad for the chords.
// Created on first use so nothing touches the audio context before the user clicks.
function synths() {
  if (!melodySynth) {
    melodySynth = new Tone.Synth({
      oscillator: { type: 'triangle' },
      envelope: { attack: 0.01, decay: 0.1, sustain: 0.6, release: 0.3 },
    }).toDestination()
  }
  if (!chordSynth) {
    chordSynth = new Tone.PolySynth(Tone.Synth, {
      oscillator: { type: 'sine' },
      envelope: { attack: 0.05, decay: 0.3, sustain: 0.5, release: 0.8 },
    }).toDestination()
    chordSynth.volume.value = -12
  }
  return { melodySynth, chordSynth }
}

/** Must be called from a user gesture (click) before any sound can play. */
export async function ensureAudio() {
  if (Tone.getContext().state !== 'running') await Tone.start()
}

export async function previewNote(note: Note) {
  await ensureAudio()
  synths().melodySynth.triggerAttackRelease(note, '8n')
}

export function stop() {
  const transport = Tone.getTransport()
  transport.stop()
  transport.cancel()
  chordSynth?.releaseAll()
  melodySynth?.triggerRelease()
}

/**
 * Play the 16-note melody, optionally with one sustained chord per measure.
 * onBeat(i) is called in sync with the audio (i = 0..15), then onBeat(null) at the end.
 */
export async function play(
  melody: Note[],
  chords: ChordOut[] | null,
  onBeat: (index: number | null) => void,
) {
  await ensureAudio()
  stop()
  const { melodySynth: lead, chordSynth: pad } = synths()
  const transport = Tone.getTransport()
  const draw = Tone.getDraw()
  transport.bpm.value = BPM

  // one melody note per beat, and move the highlight in the grid at the same time
  melody.forEach((note, i) => {
    transport.schedule((time) => {
      lead.triggerAttackRelease(note, QUARTER * 0.9, time)
      draw.schedule(() => onBeat(i), time)
    }, i * QUARTER)
  })

  // one chord held for the whole measure
  chords?.forEach((chord, m) => {
    transport.schedule((time) => {
      pad.triggerAttackRelease(chord.voicing, MEASURE * 0.95, time)
    }, m * MEASURE)
  })

  // after the last note: clear the highlight and stop
  transport.schedule((time) => {
    draw.schedule(() => onBeat(null), time)
    // stop on the next tick so this callback is not cancelled mid-flight
    setTimeout(() => stop(), 0)
  }, melody.length * QUARTER + 0.6)

  transport.start('+0.05')
}
