export function voiceSession(language, status, transcript, finished) {
  let stopped = false, context, stream, socket, capture, timer, silence;
  let playAt = 0, playing = false;
  const sources = new Set();

  function resetAudio() {
    clearTimeout(silence);
    for (const source of sources) source.stop();
    sources.clear();
    playAt = 0;
    playing = false;
  }
  function stop(reason = "") {
    if (stopped) return;
    stopped = true;
    clearTimeout(timer);
    resetAudio();
    capture?.disconnect();
    stream?.getTracks().forEach(track => track.stop());
    socket?.close();
    context?.close();
    finished(reason);
  }
  function play(bytes) {
    const pcm = new Int16Array(bytes);
    const buffer = context.createBuffer(1, pcm.length, 24000);
    const samples = buffer.getChannelData(0);
    for (let i = 0; i < pcm.length; i++) samples[i] = pcm[i] / 32768;
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(context.destination);
    sources.add(source);
    source.onended = () => sources.delete(source);
    playAt = Math.max(context.currentTime + .025, playAt);
    source.start(playAt);
    playAt += buffer.duration;
    playing = true;
    status("Speaking", "Microphone paused during playback.");
    clearTimeout(silence);
    silence = setTimeout(() => {
      playing = false;
      status("Listening", "Speak now. Repeat slowly if misunderstood.");
    }, (playAt - context.currentTime) * 1000 + 350);
  }
  async function start() {
    if (!navigator.mediaDevices?.getUserMedia || !window.AudioWorkletNode)
      return stop("Voice needs a supported browser on localhost or HTTPS. Use text instead.");
    try {
      status("Starting", "Allow microphone access to continue.");
      context = new AudioContext({sampleRate:16000});
      await context.resume();
      if (stopped) return;
      await context.audioWorklet.addModule("./capture.js");
      if (stopped) return;
      stream = await navigator.mediaDevices.getUserMedia({
        audio:{channelCount:1, echoCancellation:true, noiseSuppression:true}
      });
      if (stopped) return stream.getTracks().forEach(track => track.stop());
      stream.getAudioTracks()[0].onended = () => stop("Microphone disconnected.");
      capture = new AudioWorkletNode(context, "capture");
      status("Connecting", "Connecting to Gemini Live…");
      // Establish a same-origin HttpOnly cookie before a voice-first conversation.
      const session = await fetch("/api/session", {method:"POST", signal:AbortSignal.timeout(5000)});
      if (stopped) return;
      if (!session.ok) return stop("Could not start a session. Try again.");
      const url = new URL("/api/voice", location.href);
      url.protocol = location.protocol === "https:" ? "wss:" : "ws:";
      url.searchParams.set("language", language);
      socket = new WebSocket(url);
      socket.binaryType = "arraybuffer";
      timer = setTimeout(() => stop("Connection timed out. Try again."), 18000);
      socket.onclose = event => stop(event.reason || "Voice disconnected. Try again or use text.");
      socket.onmessage = ({data}) => {
        if (stopped) return;
        try {
          if (data instanceof ArrayBuffer) return play(data);
          const event = JSON.parse(data);
          if (event.type === "ready") {
            clearTimeout(timer);
            status("Listening", "Speak now. Pause after your question.");
            context.createMediaStreamSource(stream).connect(capture);
            capture.connect(context.destination);
            capture.port.onmessage = ({data}) => {
              if (!stopped && !playing && !sources.size && socket.readyState === 1 &&
                  socket.bufferedAmount < 32000) socket.send(data);
            };
          } else if (event.type === "interrupt") {
            resetAudio();
            status("Listening", "Please repeat your question slowly.");
          } else transcript(event);
        } catch { stop("Could not play the reply. Try text."); }
      };
    } catch (error) {
      stop(error.name === "NotAllowedError" ? "Microphone access denied. Allow it in browser settings or use text." :
        "Could not start audio. Check your microphone or use text.");
    }
  }
  start();
  return stop;
}
