(() => {
    const palette = ["#795be8", "#f0a04b", "#59a0ed", "#39ae82", "#e66f91", "#48b6bd"];
    const readChartData = (canvas) => ({
        labels: JSON.parse(canvas.dataset.labels || "[]"),
        values: JSON.parse(canvas.dataset.values || "[]"),
    });

    const trend = document.getElementById("trendChart");
    if (trend && window.Chart) {
        const { labels, values } = readChartData(trend);
        new Chart(trend, {
            type: "line",
            data: {
                labels,
                datasets: [{
                    label: "Interactions",
                    data: values,
                    borderColor: "#795be8",
                    backgroundColor: (context) => {
                        const gradient = context.chart.ctx.createLinearGradient(0, 0, 0, 260);
                        gradient.addColorStop(0, "rgba(121, 91, 232, .20)");
                        gradient.addColorStop(1, "rgba(121, 91, 232, 0)");
                        return gradient;
                    },
                    fill: true,
                    tension: .4,
                    borderWidth: 2,
                    pointRadius: 3,
                    pointHoverRadius: 5,
                    pointBackgroundColor: "#fff",
                    pointBorderColor: "#795be8",
                }],
            },
            options: {
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { grid: { display: false }, border: { display: false }, ticks: { color: "#9ba0b0", font: { size: 10 } } },
                    y: { beginAtZero: true, grid: { color: "rgba(140,145,165,.12)" }, border: { display: false }, ticks: { color: "#9ba0b0", font: { size: 10 }, maxTicksLimit: 5 } },
                },
            },
        });
    }

    const platform = document.getElementById("platformChart");
    if (platform && window.Chart) {
        const { labels, values } = readChartData(platform);
        const colors = labels.map((_, index) => palette[index % palette.length]);
        const isDonut = platform.closest(".donut-wrap") !== null;
        new Chart(platform, {
            type: isDonut ? "doughnut" : "bar",
            data: {
                labels,
                datasets: [{
                    data: values,
                    backgroundColor: colors,
                    borderWidth: 0,
                    borderRadius: isDonut ? 0 : 5,
                    hoverOffset: isDonut ? 4 : 0,
                }],
            },
            options: {
                maintainAspectRatio: false,
                cutout: isDonut ? "74%" : undefined,
                plugins: { legend: { display: false } },
                scales: isDonut ? {} : {
                    x: { grid: { display: false }, border: { display: false }, ticks: { color: "#9ba0b0", font: { size: 10 } } },
                    y: { beginAtZero: true, grid: { color: "rgba(140,145,165,.12)" }, border: { display: false }, ticks: { color: "#9ba0b0", font: { size: 10 }, maxTicksLimit: 5 } },
                },
            },
        });
        const legend = document.getElementById("platformLegend");
        if (legend) {
            legend.innerHTML = labels.map((label, index) => `
                <span class="legend-entry">
                    <span class="legend-name"><i class="legend-swatch" style="background:${colors[index]}"></i>${label}</span>
                    <strong>${Number(values[index]).toLocaleString()}</strong>
                </span>`).join("");
        }
    }

    const themeButton = document.getElementById("themeToggle");
    if (themeButton) {
        const storedTheme = localStorage.getItem("vibevy-theme") || localStorage.getItem("socially-theme");
        if (storedTheme === "dark") document.body.classList.add("dark-mode");
        const updateIcon = () => {
            themeButton.innerHTML = document.body.classList.contains("dark-mode")
                ? '<i class="bi bi-sun"></i>'
                : '<i class="bi bi-moon-stars"></i>';
        };
        updateIcon();
        themeButton.addEventListener("click", () => {
            document.body.classList.toggle("dark-mode");
            localStorage.setItem("vibevy-theme", document.body.classList.contains("dark-mode") ? "dark" : "light");
            updateIcon();
        });
    }

    document.querySelectorAll(".share-action").forEach((button) => {
        button.addEventListener("click", async () => {
            const originalMarkup = button.innerHTML;
            try {
                await navigator.clipboard.writeText(button.dataset.shareUrl);
                button.innerHTML = '<i class="bi bi-check2"></i>';
                button.setAttribute("aria-label", "Post link copied");
                window.setTimeout(() => {
                    button.innerHTML = originalMarkup;
                    button.setAttribute("aria-label", "Copy link to post");
                }, 1600);
            } catch (error) {
                button.setAttribute("aria-label", "Unable to copy link");
                button.title = "Your browser could not copy the post link.";
            }
        });
    });

    const imageFile = document.getElementById("imageFile");
    const imagePreview = document.getElementById("imagePreview");
    const videoFile = document.getElementById("videoFile");
    const videoPreview = document.getElementById("videoPreview");
    let imagePreviewUrl = "";
    let videoPreviewUrl = "";
    if (imageFile && imagePreview) {
        imageFile.addEventListener("change", () => {
            if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl);
            const file = imageFile.files && imageFile.files[0];
            if (!file) {
                imageFile.setCustomValidity("");
                imagePreview.hidden = true;
                imagePreview.removeAttribute("src");
                if (postType && mediaUrlInput) mediaUrlInput.required = postType.value === "photo";
                return;
            }
            const allowedImage = file.type.startsWith("image/")
                || /\.(jpe?g|png|gif|webp)$/i.test(file.name);
            if (!allowedImage || file.size > 8 * 1024 * 1024) {
                imageFile.setCustomValidity("Choose an image smaller than 8 MB.");
                imageFile.reportValidity();
                imageFile.value = "";
                imagePreview.hidden = true;
                return;
            }
            imageFile.setCustomValidity("");
            imagePreviewUrl = URL.createObjectURL(file);
            imagePreview.src = imagePreviewUrl;
            imagePreview.hidden = false;
            if (videoFile) videoFile.value = "";
            if (videoPreview) {
                videoPreview.pause();
                videoPreview.removeAttribute("src");
                videoPreview.load();
                videoPreview.hidden = true;
            }
            if (postType && mediaUrlInput) {
                postType.value = "photo";
                mediaUrlInput.required = false;
                postType.dispatchEvent(new Event("change"));
            }
        });
    }

    if (videoFile && videoPreview) {
        videoFile.addEventListener("change", () => {
            if (videoPreviewUrl) URL.revokeObjectURL(videoPreviewUrl);
            const file = videoFile.files && videoFile.files[0];
            if (!file) {
                videoFile.setCustomValidity("");
                videoPreview.pause();
                videoPreview.removeAttribute("src");
                videoPreview.load();
                videoPreview.hidden = true;
                return;
            }
            const allowedVideo = file.type.startsWith("video/")
                || /\.(mp4|webm)$/i.test(file.name);
            if (!allowedVideo || file.size > 8 * 1024 * 1024) {
                videoFile.setCustomValidity("Choose an MP4 or WebM video smaller than 8 MB.");
                videoFile.reportValidity();
                videoFile.value = "";
                videoPreview.hidden = true;
                return;
            }
            videoFile.setCustomValidity("");
            if (imageFile) imageFile.value = "";
            if (imagePreview) {
                imagePreview.removeAttribute("src");
                imagePreview.hidden = true;
            }
            videoPreviewUrl = URL.createObjectURL(file);
            videoPreview.src = videoPreviewUrl;
            videoPreview.muted = false;
            videoPreview.volume = 1;
            videoPreview.hidden = false;
            if (postType) {
                postType.value = "reel";
                postType.dispatchEvent(new Event("change"));
            }
            if (mediaUrlInput) mediaUrlInput.required = false;
        });
    }

    const postType = document.getElementById("postType");
    const imageUploadWrap = document.getElementById("imageUploadWrap");
    const videoUploadWrap = document.getElementById("videoUploadWrap");
    const mediaUrlInput = document.getElementById("mediaUrl");
    if (postType && imageUploadWrap && mediaUrlInput) {
        const syncPostFormat = () => {
            const isPhoto = postType.value === "photo";
            const isReel = postType.value === "reel";
            imageUploadWrap.hidden = !isPhoto;
            if (videoUploadWrap) videoUploadWrap.hidden = !isReel;
            mediaUrlInput.placeholder = isReel ? "https://.../video.mp4" : "https://...";
            if (!isPhoto && imageFile && imageFile.files && imageFile.files.length) {
                imageFile.value = "";
                imageFile.setCustomValidity("");
                if (imagePreview) {
                    imagePreview.removeAttribute("src");
                    imagePreview.hidden = true;
                }
            }
            if (!isReel && videoFile && videoFile.files && videoFile.files.length) {
                videoFile.value = "";
                videoFile.setCustomValidity("");
                if (videoPreview) {
                    videoPreview.pause();
                    videoPreview.removeAttribute("src");
                    videoPreview.load();
                    videoPreview.hidden = true;
                }
            }
            mediaUrlInput.required = (isReel && !(videoFile && videoFile.files && videoFile.files.length))
                || (isPhoto && !(imageFile && imageFile.files && imageFile.files.length));
        };
        postType.addEventListener("change", syncPostFormat);
        syncPostFormat();
    }
    window.addEventListener("beforeunload", () => {
        if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl);
        if (videoPreviewUrl) URL.revokeObjectURL(videoPreviewUrl);
    });

    document.querySelectorAll("video[controls]").forEach((video) => {
        video.defaultMuted = false;
        video.muted = false;
        video.volume = 1;
    });

    const conversation = document.getElementById("conversation");
    if (conversation) {
        const contactId = Number(conversation.dataset.contactId);
        const currentId = Number(conversation.dataset.currentId);
        const messageList = document.getElementById("messageList");
        const messageForm = document.getElementById("messageForm");
        const messageInput = document.getElementById("messageInput");
        const messageHint = document.getElementById("messageSendHint");
        const callPanel = document.getElementById("callPanel");
        const callStatus = document.getElementById("callStatus");
        const incomingCall = document.getElementById("incomingCall");
        const incomingCallType = document.getElementById("incomingCallType");
        const callVideos = document.getElementById("callVideos");
        const localVideo = document.getElementById("localVideo");
        const remoteVideo = document.getElementById("remoteVideo");
        const remoteAudio = document.getElementById("remoteAudio");
        const localVideoWrap = document.getElementById("localVideoWrap");
        const remoteVideoFallback = document.getElementById("remoteVideoFallback");
        let messageCursor = Number(conversation.dataset.messageCursor || 0);
        let signalCursor = Number(conversation.dataset.signalCursor || 0);
        let callId = "";
        let callMode = "audio";
        let peer = null;
        let localStream = null;
        let incomingOffer = null;
        let pendingCandidates = [];
        let queuedLocalCandidates = [];
        let callOfferSent = false;

        const formatMessageTime = (value) => {
            const time = value && value.slice(11, 16);
            return time || new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        };

        const addMessage = (message) => {
            if (!message || Number(message.id) <= messageCursor) return;
            const welcome = document.getElementById("conversationWelcome");
            if (welcome) welcome.remove();
            const row = document.createElement("article");
            row.className = `message-row ${Number(message.sender_id) === currentId ? "message-mine" : ""}`;
            row.dataset.messageId = String(message.id);
            const bubble = document.createElement("div");
            bubble.className = "message-bubble";
            const body = document.createElement("span");
            body.textContent = message.body;
            const time = document.createElement("time");
            time.textContent = formatMessageTime(message.created_at);
            bubble.append(body, time);
            row.append(bubble);
            messageList.append(row);
            messageCursor = Math.max(messageCursor, Number(message.id));
            messageList.scrollTop = messageList.scrollHeight;
        };

        const pollChatMessages = async () => {
            try {
                const response = await fetch(`${conversation.dataset.messageUrl}?after=${messageCursor}`, {
                    headers: { Accept: "application/json" },
                    credentials: "same-origin",
                });
                if (!response.ok) throw new Error("Could not refresh this conversation.");
                const result = await response.json();
                result.messages.forEach(addMessage);
            } catch (error) {
                messageHint.textContent = "Connection paused. Messages will retry automatically.";
            }
        };

        messageList.scrollTop = messageList.scrollHeight;
        messageForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            const body = messageInput.value.trim();
            if (!body) return;
            const submit = messageForm.querySelector("button[type='submit']");
            submit.disabled = true;
            messageHint.textContent = "";
            try {
                const response = await fetch(conversation.dataset.sendUrl, {
                    method: "POST",
                    credentials: "same-origin",
                    headers: { "Content-Type": "application/json", Accept: "application/json" },
                    body: JSON.stringify({ body }),
                });
                const result = await response.json();
                if (!response.ok) throw new Error(result.error || "Your message could not be sent.");
                messageInput.value = "";
                addMessage(result.message);
                messageInput.focus();
            } catch (error) {
                messageHint.textContent = error.message || "Your message could not be sent.";
            } finally {
                submit.disabled = false;
            }
        });
        messageInput.addEventListener("input", () => {
            messageInput.style.height = "auto";
            messageInput.style.height = `${Math.min(messageInput.scrollHeight, 110)}px`;
        });
        messageInput.addEventListener("keydown", (event) => {
            if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                messageForm.requestSubmit();
            }
        });

        const showCallPanel = (visible) => {
            callPanel.hidden = !visible;
        };
        const sendSignal = async (kind, payload = {}, id = callId) => {
            if (!id) throw new Error("The call is no longer active.");
            const response = await fetch(conversation.dataset.signalUrl, {
                method: "POST",
                credentials: "same-origin",
                headers: { "Content-Type": "application/json", Accept: "application/json" },
                body: JSON.stringify({ call_id: id, kind, payload }),
            });
            if (!response.ok) {
                const result = await response.json();
                throw new Error(result.error || "Call signaling failed.");
            }
        };
        const flushLocalCandidates = async () => {
            callOfferSent = true;
            for (const candidate of queuedLocalCandidates) {
                await sendSignal("ice", { candidate });
            }
            queuedLocalCandidates = [];
        };
        const updateCallStatus = (text) => {
            callStatus.textContent = text;
        };
        const clearPeer = () => {
            if (peer) {
                peer.ontrack = null;
                peer.onicecandidate = null;
                peer.onconnectionstatechange = null;
                peer.close();
            }
            peer = null;
            if (localStream) localStream.getTracks().forEach((track) => track.stop());
            localStream = null;
            localVideo.srcObject = null;
            remoteVideo.srcObject = null;
            remoteAudio.srcObject = null;
            pendingCandidates = [];
        };
        const resetCall = (message = "Call ended") => {
            clearPeer();
            callId = "";
            callMode = "audio";
            incomingOffer = null;
            queuedLocalCandidates = [];
            callOfferSent = false;
            incomingCall.hidden = true;
            callVideos.hidden = true;
            remoteVideoFallback.hidden = false;
            localVideoWrap.hidden = false;
            showCallPanel(false);
            updateCallStatus(message);
        };
        const attachQueuedCandidates = async () => {
            if (!peer || !peer.remoteDescription) return;
            const candidates = pendingCandidates;
            pendingCandidates = [];
            for (const candidate of candidates) {
                await peer.addIceCandidate(candidate);
            }
        };
        const createPeer = (mode) => {
            peer = new RTCPeerConnection({
                iceServers: [{ urls: "stun:stun.l.google.com:19302" }],
            });
            peer.onicecandidate = (event) => {
                if (event.candidate && callId) {
                    const candidate = event.candidate.toJSON();
                    if (!callOfferSent) {
                        queuedLocalCandidates.push(candidate);
                    } else {
                        sendSignal("ice", { candidate }).catch((error) => {
                            updateCallStatus(error.message);
                        });
                    }
                }
            };
            peer.ontrack = (event) => {
                const stream = event.streams[0];
                if (mode === "video") {
                    remoteVideo.srcObject = stream;
                    remoteVideo.play().catch(() => {
                        updateCallStatus("Call connected. Tap the video to start playback.");
                    });
                    remoteVideoFallback.hidden = true;
                } else {
                    remoteVideoFallback.hidden = false;
                    remoteVideoFallback.querySelector("span").textContent = "Voice call connected";
                    remoteAudio.srcObject = stream;
                    remoteAudio.play().catch(() => {
                        updateCallStatus("Call connected. Tap the page to enable audio.");
                    });
                }
            };
            peer.onconnectionstatechange = () => {
                if (!peer) return;
                if (peer.connectionState === "connected") {
                    updateCallStatus(callMode === "video" ? "Video call connected" : "Voice call connected");
                } else if (peer.connectionState === "failed") {
                    updateCallStatus("Call could not connect. This network may need a TURN relay.");
                } else if (peer.connectionState === "disconnected") {
                    updateCallStatus("Connection interrupted. Trying to reconnect...");
                }
            };
            localStream.getTracks().forEach((track) => peer.addTrack(track, localStream));
        };
        const requestMedia = async (mode) => {
            if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                throw new Error("Camera and microphone access requires HTTPS or localhost.");
            }
            localStream = await navigator.mediaDevices.getUserMedia({
                audio: true,
                video: mode === "video",
            });
            localVideo.srcObject = localStream;
            localVideoWrap.hidden = mode !== "video";
            remoteVideoFallback.hidden = false;
            remoteVideoFallback.querySelector("span").textContent = mode === "video"
                ? "Waiting for video..."
                : "Voice call";
            callVideos.classList.toggle("audio-only", mode !== "video");
            callVideos.hidden = false;
        };

        document.querySelectorAll("[data-start-call]").forEach((button) => {
            button.addEventListener("click", async () => {
                if (callId) {
                    updateCallStatus("Finish the current call before starting another.");
                    return;
                }
                callId = crypto.randomUUID().replaceAll("-", "");
                callMode = button.dataset.startCall;
                showCallPanel(true);
                incomingCall.hidden = true;
                updateCallStatus(`Requesting ${callMode === "video" ? "camera and microphone" : "microphone"} access...`);
                try {
                    await requestMedia(callMode);
                    createPeer(callMode);
                    updateCallStatus("Calling...");
                    const offer = await peer.createOffer();
                    await peer.setLocalDescription(offer);
                    await sendSignal("offer", {
                        type: offer.type,
                        sdp: offer.sdp,
                        mode: callMode,
                    });
                    await flushLocalCandidates();
                } catch (error) {
                    resetCall(error.message || "Call could not be started.");
                    showCallPanel(true);
                }
            });
        });

        document.getElementById("acceptCall").addEventListener("click", async () => {
            if (!incomingOffer || !callId) return;
            incomingCall.hidden = true;
            try {
                await requestMedia(callMode);
                createPeer(callMode);
                await peer.setRemoteDescription(incomingOffer);
                await attachQueuedCandidates();
                const answer = await peer.createAnswer();
                await peer.setLocalDescription(answer);
                await sendSignal("answer", { type: answer.type, sdp: answer.sdp });
                await flushLocalCandidates();
                updateCallStatus("Connecting...");
            } catch (error) {
                try {
                    await sendSignal("reject", {});
                } catch (signalError) {
                    updateCallStatus(signalError.message);
                }
                resetCall(error.message || "Could not answer the call.");
            }
        });

        document.getElementById("declineCall").addEventListener("click", async () => {
            try {
                await sendSignal("reject", {});
            } catch (error) {
                updateCallStatus(error.message);
            }
            resetCall("Call declined");
        });
        document.getElementById("endCall").addEventListener("click", async () => {
            try {
                await sendSignal("end", {});
            } catch (error) {
                updateCallStatus(error.message);
            }
            resetCall("Call ended");
        });

        const handleSignal = async (signal) => {
            if (signal.kind === "offer") {
                if (callId) return;
                callId = signal.call_id;
                callMode = signal.payload.mode === "video" ? "video" : "audio";
                incomingOffer = { type: signal.payload.type, sdp: signal.payload.sdp };
                showCallPanel(true);
                incomingCall.hidden = false;
                callVideos.hidden = true;
                incomingCallType.textContent = callMode;
                updateCallStatus("Incoming call");
                return;
            }
            if (!callId || signal.call_id !== callId) return;
            if (signal.kind === "answer" && peer && !peer.remoteDescription) {
                await peer.setRemoteDescription(signal.payload);
                await attachQueuedCandidates();
                updateCallStatus("Connecting...");
            } else if (signal.kind === "ice") {
                const candidate = signal.payload.candidate;
                if (peer && peer.remoteDescription) {
                    await peer.addIceCandidate(candidate);
                } else {
                    pendingCandidates.push(candidate);
                }
            } else if (signal.kind === "reject") {
                resetCall("Call declined");
            } else if (signal.kind === "end") {
                resetCall("Call ended");
            }
        };
        const pollSignals = async () => {
            try {
                const response = await fetch(`${conversation.dataset.signalUrl}?after=${signalCursor}`, {
                    headers: { Accept: "application/json" },
                    credentials: "same-origin",
                });
                if (!response.ok) throw new Error("Call updates are unavailable.");
                const result = await response.json();
                for (const signal of result.signals) {
                    signalCursor = Math.max(signalCursor, Number(signal.id));
                    try {
                        await handleSignal(signal);
                    } catch (error) {
                        updateCallStatus(error.message || "Could not update the call.");
                    }
                }
            } catch (error) {
                if (callId) updateCallStatus(error.message);
            }
        };
        window.setInterval(pollChatMessages, 2000);
        window.setInterval(pollSignals, 1200);
        pollChatMessages();
        pollSignals();
        window.addEventListener("beforeunload", () => {
            if (peer && callId) {
                sendSignal("end", {}).catch(() => {});
            }
            clearPeer();
        });
    }

    const registerForm = document.getElementById("registerForm");
    if (registerForm) {
        registerForm.addEventListener("submit", (event) => {
            const password = document.getElementById("newPassword").value;
            const confirmation = document.getElementById("confirmPassword").value;
            if (password !== confirmation) {
                event.preventDefault();
                document.getElementById("confirmPassword").setCustomValidity("Passwords do not match.");
                document.getElementById("confirmPassword").reportValidity();
            }
        });
        document.getElementById("confirmPassword").addEventListener("input", (event) => {
            event.currentTarget.setCustomValidity("");
        });
    }
})();
