import { useState, useEffect, useRef } from "react";
import * as Tone from "tone";

export function useWebAudio(audioUrl: string) {
  const [analyserNode, setAnalyserNode] = useState<AnalyserNode | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const audioElRef = useRef<HTMLAudioElement>(null);
  const mediaSourcesRef = useRef(
    new WeakMap<HTMLAudioElement, MediaElementAudioSourceNode>(),
  );

  useEffect(() => {
    if (!audioUrl) return;

    const rawCtx = Tone.getContext().rawContext as AudioContext;
    void Tone.start();

    let analyser = analyserRef.current;
    if (!analyser) {
      analyser = rawCtx.createAnalyser();
      analyser.fftSize = 4096;
      analyser.smoothingTimeConstant = 0.8;
      analyser.minDecibels = -90;
      analyser.maxDecibels = -25;

      // Tap the analyser off Tone's destination
      Tone.getDestination().connect(analyser);

      analyserRef.current = analyser;
      setAnalyserNode(analyser);
    }

    // AudioPlayer unmounts between generations, creating a new <audio> element
    // each time; createMediaElementSource can only be called once per element.
    const audioEl = audioElRef.current;
    if (!audioEl) return;

    const tap = analyser;
    let mediaSource: MediaElementAudioSourceNode | undefined;
    const connect = () => {
      if (mediaSource) return;
      mediaSource = mediaSourcesRef.current.get(audioEl);
      if (!mediaSource) {
        mediaSource = rawCtx.createMediaElementSource(audioEl);
        mediaSourcesRef.current.set(audioEl, mediaSource);
      }
      mediaSource.connect(tap);
      mediaSource.connect(rawCtx.destination);
    };

    // Routing an element into a suspended context silences it, so wait
    // for "running" (Safari can stay suspended after the fetch resolves).
    const handleStateChange = () => {
      if (rawCtx.state === "running") connect();
    };
    const handlePlay = () => {
      void Tone.start();
    };
    handleStateChange();
    rawCtx.addEventListener("statechange", handleStateChange);
    audioEl.addEventListener("play", handlePlay);

    return () => {
      rawCtx.removeEventListener("statechange", handleStateChange);
      audioEl.removeEventListener("play", handlePlay);
      mediaSource?.disconnect();
    };
  }, [audioUrl]);

  return { analyserNode, audioElRef };
}
