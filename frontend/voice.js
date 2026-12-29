export function voiceSession(language, status, transcript, finished) {
  let stopped = false, context, stream, socket, capture, timer, silence;
  let playAt = 0, playing = false, retried = false, input;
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
    input?.disconnect();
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
    let stage = "audio setup";
    try {
      status("Starting", "Checking voice configuration…");
      context = new AudioContext({sampleRate:16000});
      await context.resume();
      if (stopped) return;
      stage = "FastAPI session";
      // Establish a same-origin HttpOnly cookie before a voice-first conversation.
      const session = await fetch("/api/session", {method:"POST", signal:AbortSignal.timeout(5000)});
      if (stopped) return;
      if (!session.ok) return stop("Could not start a session. Try again.");
      const {voice_missing, busy} = await session.json();
      if (stopped) return;
      if (voice_missing?.length) return stop("Server setup: Set " + voice_missing.join(" and ") + " in .env and restart.");
      if (busy) return stop("Another turn is active. Finish it before restarting.");
      stage = "audio worklet";
      await context.audioWorklet.addModule("./capture.js");
      if (stopped) return;
      stage = "microphone";
      status("Starting", "Allow microphone access to continue.");
      stream = await navigator.mediaDevices.getUserMedia({
        audio:{channelCount:1, echoCancellation:true, noiseSuppression:true}
      });
      if (stopped) return stream.getTracks().forEach(track => track.stop());
      stream.getAudioTracks()[0].onended = () => stop("Microphone disconnected.");
      capture = new AudioWorkletNode(context, "capture");
      status("Connecting", "Connecting to Gemini Live…");
      stage = "WebSocket";
      const url = new URL("/api/voice", location.href);
      url.protocol = location.protocol === "https:" ? "wss:" : "ws:";
      url.searchParams.set("language", language);
      stage = "microphone input";
      input = context.createMediaStreamSource(stream);
      stage = "WebSocket";
      capture.onprocessorerror = () => stop("Audio capture stopped. Restart voice or use text.");
      connect(url);
    } catch (error) {
      stop(error.name === "NotAllowedError" ? "Microphone access denied. Allow it in browser settings or use text." :
        stage + " failed. " + (stage === "FastAPI session" ? "Check the server connection." :
          stage === "WebSocket" ? "Check HTTPS and WebSocket access." : "Try Chrome or Edge and check the microphone."));
    }
  }

  function connect(url) {
    if (stopped) return;
    let opened = false;
    try { socket = new WebSocket(url); }
    catch { return stop("Browser blocked the WebSocket. Check HTTPS and site permissions."); }
    socket.onopen = () => {
      opened = true;
      status("Connecting", "FastAPI connected. Waiting for Gemini Live setup…");
    };
    socket.binaryType = "arraybuffer";
    timer = setTimeout(() => stop("FastAPI did not confirm Live readiness in time."), 22000);
    socket.onclose = event => {
      if (stopped) return;
      clearTimeout(timer);
      input.disconnect();
      capture.disconnect();
      capture.port.onmessage = null;
      resetAudio();
      // Only retry a transport failure once. Never replay old microphone frames.
      if (!retried && (event.code === 1006 || event.reason.startsWith("stream/TRANSPORT:"))) {
        retried = true;
        status("Reconnecting", "Microphone paused. Please wait before repeating.");
        timer = setTimeout(() => connect(url), 1200);
        return;
      }
      stop(event.reason || (opened ? "FastAPI connection lost. Check the server log for the Live stage." :
        "WebSocket upgrade failed. Check the site origin and HTTPS proxy settings."));
    };
    socket.onmessage = ({data}) => {
      if (stopped) return;
      try {
        if (data instanceof ArrayBuffer) return play(data);
        const event = JSON.parse(data);
        if (event.type === "ready") {
          clearTimeout(timer);
          status("Listening", event.tools === false ? "Basic voice mode. Live tools unavailable." :
            retried ? "Reconnected. Please repeat your last sentence." : "Speak now. Pause after your question.");
          input.connect(capture);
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
  }
  start();
  return stop;
}
