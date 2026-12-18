import { useEffect, useRef, useState } from "react";

const asDataUrl = (blob: Blob) => new Promise<string>((done, fail) => {
  const reader = new FileReader();
  reader.onload = () => done(reader.result as string);
  reader.onerror = () => fail(reader.error);
  reader.readAsDataURL(blob);
});

/** Shrinks a photo to at most 1000px and re-saves it as JPEG, which drops location data. */
export async function smallPhoto(file: File) {
  const image = await createImageBitmap(file);
  const scale = Math.min(1, 1000 / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.round(image.height * scale);
  canvas.getContext("2d")!.drawImage(image, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.8);
}

/** Records up to 30 seconds of audio. */
export function useRecorder(onDone: (dataUrl: string) => void) {
  const recorder = useRef<MediaRecorder | null>(null);
  const [recording, setRecording] = useState(false);

  async function start() {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const next = new MediaRecorder(stream, { audioBitsPerSecond: 32_000 });
    const parts: Blob[] = [];
    next.ondataavailable = (e) => parts.push(e.data);
    next.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      setRecording(false);
      onDone(await asDataUrl(new Blob(parts, { type: next.mimeType })));
    };
    next.start();
    recorder.current = next;
    setRecording(true);
    setTimeout(() => next.state === "recording" && next.stop(), 30_000);
  }

  const stop = () => recorder.current?.state === "recording" && recorder.current.stop();
  useEffect(() => () => { stop(); }, []);
  return { recording, start, stop };
}

/** Speech to text using the browser's own recogniser, where it has one. */
export function useDictation(onText: (text: string) => void) {
  const current = useRef<any>(null);
  const [listening, setListening] = useState(false);
  const [problem, setProblem] = useState("");
  const Recognition = (window as any).SpeechRecognition ?? (window as any).webkitSpeechRecognition;

  function start() {
    const next = new Recognition();
    next.lang = navigator.language;
    next.continuous = true;
    next.onresult = (e: any) => {
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) onText(e.results[i][0].transcript.trim());
      }
    };
    next.onerror = () => setProblem("I couldn't hear you. Check the microphone, or type instead.");
    next.onend = () => setListening(false);
    setProblem("");
    next.start();
    current.current = next;
    setListening(true);
  }

  const stop = () => current.current?.stop();
  useEffect(() => () => { stop(); }, []);
  return { supported: !!Recognition, listening, problem, start, stop };
}

export const SPEECH_NOTE = "Your browser turns speech into text. Some browsers, including Chrome, send the audio to their own servers to do that. Auradia keeps only the text.";

/** A soft two-note pad made in the browser, so no audio file is needed. */
export function softPad() {
  const audio = new AudioContext();
  const volume = audio.createGain();
  volume.gain.setValueAtTime(0, audio.currentTime);
  volume.gain.linearRampToValueAtTime(0.06, audio.currentTime + 2);
  volume.connect(audio.destination);
  for (const hz of [174, 261.6]) {
    const tone = audio.createOscillator();
    tone.frequency.value = hz;
    tone.connect(volume);
    tone.start();
  }
  return () => { audio.close(); };
}
