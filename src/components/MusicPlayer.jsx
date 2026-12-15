import { useCallback, useEffect, useRef, useState } from 'react'

// Put your own track at public/music/love-theme.mp3 (same name) or change SRC.
// Browsers block sound until the visitor interacts, so the music starts on the
// first click / tap / key press, fades in, and loops. Press M (or the button) to toggle.
const SRC = `${import.meta.env.BASE_URL}music/love-theme.mp3`
const VOLUME = 0.55

export default function MusicPlayer({ playId }) {
  const enabled = !new URLSearchParams(window.location.search).has('nomusic')
  const audio = useRef(null)
  const timer = useRef(0)
  const wanted = useRef(true) // does the visitor want music?
  const [playing, setPlaying] = useState(false)

  const fadeTo = useCallback((target, done) => {
    const a = audio.current
    if (!a) return
    clearInterval(timer.current)
    timer.current = setInterval(() => {
      const step = target > a.volume ? 0.02 : -0.04
      a.volume = Math.min(1, Math.max(0, a.volume + step))
      if (Math.abs(a.volume - target) < 0.03) {
        a.volume = target
        clearInterval(timer.current)
        done && done()
      }
    }, 50)
  }, [])

  const start = useCallback(() => {
    const a = audio.current
    if (!a || !wanted.current || !a.paused) return
    a.play().then(() => { setPlaying(true); fadeTo(VOLUME) }).catch(() => {})
  }, [fadeTo])

  const toggle = useCallback(() => {
    const a = audio.current
    if (!a) return
    if (a.paused) {
      wanted.current = true
      start()
    } else {
      wanted.current = false
      setPlaying(false)
      fadeTo(0, () => a.pause())
    }
  }, [fadeTo, start])

  useEffect(() => {
    if (!enabled) return
    const a = new Audio(SRC)
    a.loop = true
    a.volume = 0
    a.preload = 'auto'
    audio.current = a
    start() // works if the browser already allows autoplay

    const first = () => start()
    const onKey = (e) => {
      if (e.key === 'm' || e.key === 'M') toggle()
      else start()
    }
    window.addEventListener('pointerdown', first)
    window.addEventListener('touchend', first)
    window.addEventListener('keydown', onKey)
    return () => {
      clearInterval(timer.current)
      window.removeEventListener('pointerdown', first)
      window.removeEventListener('touchend', first)
      window.removeEventListener('keydown', onKey)
      a.pause()
      audio.current = null
    }
  }, [enabled, start, toggle])

  // replaying the flower (R) restarts the music with it
  useEffect(() => {
    if (playId > 0 && audio.current) audio.current.currentTime = 0
  }, [playId])

  if (!enabled) return null
  return (
    <button className="music-btn" onClick={toggle} aria-label={playing ? 'Mute music' : 'Play music'} title="Music (M)">
      {playing ? (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M11 5 6 9H3v6h3l5 4V5z" />
          <path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 6a9 9 0 0 1 0 12" />
        </svg>
      ) : (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M11 5 6 9H3v6h3l5 4V5z" />
          <path d="m16 9 5 6M21 9l-5 6" />
        </svg>
      )}
    </button>
  )
}
