const translations = {

    tr: {
        newChatButton: "+ Yeni sohbet",
        newChatTitle: "Yeni sohbet",
        chatHistory: "Geçmiş sohbetler",
        messagePlaceholder: "Mesajınızı yazın...",
        send: "Gönder",
        disclaimer: "AI tarafından üretilen cevaplar hata içerebilir.",
        welcome: "Merhaba! Nasıl yardımcı olabilirim?",
        deleteChat: "Sohbeti sil",
        deleteConfirm: "Bu sohbeti silmek istiyor musunuz?",
        genericError: "Bir hata oluştu.",
        connectionError: "Sunucuya bağlanılamadı.",
        streamStartError: "Cevap akışı başlatılamadı.",
        streamError: "Cevap üretilirken hata oluştu.",
        streamInterrupted: "Cevap akışı tamamlanmadan kesildi.",
        preparing: "Cevap hazırlanıyor...",
        writing: "Cevap yazılıyor...",
        noResponse: "Cevap alınamadı.",
        notFound: "Sohbet bulunamadı.",
        invalidRequest: "Geçerli bir mesaj gönderiniz.",
        rateLimit: "Kullanım limitine ulaşıldı.",
        retryAfter: seconds => `${seconds} saniye sonra tekrar deneyiniz.`
    },

    en: {
        newChatButton: "+ New chat",
        newChatTitle: "New chat",
        chatHistory: "Chat history",
        messagePlaceholder: "Type your message...",
        send: "Send",
        disclaimer: "AI-generated responses may contain errors.",
        welcome: "Hello! How can I help you?",
        deleteChat: "Delete chat",
        deleteConfirm: "Are you sure you want to delete this chat?",
        genericError: "An error occurred.",
        connectionError: "Unable to connect to the server.",
        streamStartError: "Unable to start the response stream.",
        streamError: "An error occurred while generating the response.",
        streamInterrupted: "The response stream was interrupted.",
        preparing: "Preparing response...",
        writing: "Generating response...",
        noResponse: "No response received.",
        notFound: "Chat not found.",
        invalidRequest: "Please enter a valid message.",
        rateLimit: "Usage limit reached.",
        retryAfter: seconds => `Please try again in ${seconds} seconds.`
    }
};


// Tarayıcının tercih ettiği dili alır.
const browserLanguage = navigator.language.toLowerCase();

// Türkçe değilse İngilizce kullanır.
const language = browserLanguage.startsWith("tr") ? "tr" : "en";

// Kullanılacak çeviri paketini seçer.
const t = translations[language];

// HTML belgesinin dilini günceller.
document.documentElement.lang = language;


function applyTranslations() {

    document.querySelectorAll("[data-i18n]").forEach(element => {

        const key = element.dataset.i18n; // Çeviri anahtarını alır.

        if (typeof t[key] === "string") {
            element.textContent = t[key]; // İlgili çeviriyi gösterir.
        }
    });

    document.querySelectorAll("[data-i18n-placeholder]").forEach(element => {

        const key = element.dataset.i18nPlaceholder;

        if (typeof t[key] === "string") {
            element.placeholder = t[key]; // Placeholder metnini çevirir.
        }
    });
}


applyTranslations(); // Statik metinleri çevirir.


const sessionList = document.getElementById("session-list");
const messages = document.getElementById("chat-messages");
const newChatButton = document.getElementById("new-chat");
const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");
const status = document.getElementById("status");

let activeSessionId = null; // Aktif sohbet kimliği.
let busy = false; // İşlem durumu.


function getApiError(response) {

    if (response.status === 404) {
        return t.notFound; // Sohbet bulunamadı hatasını çevirir.
    }

    if (response.status === 422) {
        return t.invalidRequest; // Doğrulama hatasını çevirir.
    }

    if (response.status === 429) {

        const retryAfter = response.headers.get("Retry-After");

        return retryAfter
            ? `${t.rateLimit} ${t.retryAfter(retryAfter)}`
            : t.rateLimit; // Kullanım limiti hatasını çevirir.
    }

    return t.genericError; // Diğer hatalarda genel mesajı döndürür.
}


async function api(url, options = {}) {

    const response = await fetch(url, options); // API isteği gönderir.

    if (!response.ok) {
        throw new Error(getApiError(response)); // Yerelleştirilmiş hata oluşturur.
    }

    return await response.json(); // JSON cevabını döndürür.
}


function setBusy(value) {

    busy = value; // İşlem durumunu günceller.

    newChatButton.disabled = value;
    input.disabled = value || !activeSessionId;
    sendButton.disabled = value || !activeSessionId;

    sessionList.querySelectorAll("button").forEach(button => {
        button.disabled = value; // İşlem sırasında sohbet değiştirmeyi engeller.
    });
}


function scrollBottom() {
    messages.scrollTop = messages.scrollHeight; // Son mesaja kaydırır.
}


function renderMarkdown(element, content) {

    if (window.marked && window.DOMPurify) {

        const html = marked.parse(content); // Markdown'u HTML'e dönüştürür.

        element.innerHTML = DOMPurify.sanitize(html, {
            FORBID_TAGS: ["img", "iframe"]
        }); // Tehlikeli HTML içeriklerini temizler.

    } else {
        element.textContent = content; // Düz metin gösterir.
    }
}


function addMessage(content, role) {

    const element = document.createElement("div");

    if (role === "user") {

        element.className =
            "self-end max-w-[85%] whitespace-pre-wrap wrap-break-word rounded-2xl bg-zinc-700 px-4 py-3";

        element.textContent = content; // Kullanıcı mesajını gösterir.

    } else {

        element.className =
            "markdown min-w-0 self-start max-w-full text-zinc-200 leading-relaxed wrap-break-word";

        renderMarkdown(element, content); // AI cevabını biçimlendirir.
    }

    messages.appendChild(element);

    scrollBottom();

    return element;
}


async function loadSessions() {

    const sessions = await api("/sessions"); // Sohbetleri getirir.

    sessionList.replaceChildren();

    sessions.forEach(session => {

        const row = document.createElement("div");

        row.className =
            "flex items-center gap-2 rounded-lg px-2 py-2 " +
            (session.id === activeSessionId
                ? "bg-zinc-800"
                : "hover:bg-zinc-900");

        const openButton = document.createElement("button");

        openButton.className = "min-w-0 flex-1 truncate text-left text-sm";

        openButton.textContent =
            session.title === "Yeni sohbet"
                ? t.newChatTitle
                : session.title; // Varsayılan sohbet başlığını çevirir.

        openButton.disabled = busy;

        openButton.onclick = () => {
            runAction(() => openSession(session.id));
        };

        const deleteButton = document.createElement("button");

        deleteButton.className = "text-zinc-500 hover:text-red-400";
        deleteButton.textContent = "×";
        deleteButton.title = t.deleteChat;
        deleteButton.setAttribute("aria-label", t.deleteChat);
        deleteButton.disabled = busy;

        deleteButton.onclick = () => {

            if (busy) return;

            if (confirm(t.deleteConfirm)) {
                runAction(() => deleteSession(session.id));
            }
        };

        row.append(openButton, deleteButton);
        sessionList.appendChild(row);
    });

    return sessions;
}


async function openSession(sessionId) {

    const history = await api(
        `/sessions/${encodeURIComponent(sessionId)}/messages`
    ); // Konuşma geçmişini getirir.

    activeSessionId = sessionId;

    messages.replaceChildren();

    if (history.length === 0) {
        addMessage(t.welcome, "assistant"); // Karşılama mesajını çevirir.
    }

    history.forEach(message => {
        addMessage(message.content, message.role);
    });

    await loadSessions();
}


async function createSession() {

    const session = await api("/sessions", {
        method: "POST"
    }); // Yeni sohbet oluşturur.

    await openSession(session.id);
}


async function deleteSession(sessionId) {

    await api(`/sessions/${encodeURIComponent(sessionId)}`, {
        method: "DELETE"
    }); // Sohbeti siler.

    if (activeSessionId === sessionId) {

        activeSessionId = null;

        messages.replaceChildren();

        const sessions = await loadSessions();

        if (sessions.length > 0) {
            await openSession(sessions[0].id);
        } else {
            await createSession();
        }

    } else {
        await loadSessions();
    }
}


async function runAction(action) {

    if (busy) return;

    setBusy(true);

    status.textContent = "";

    try {

        await action();

    } catch (error) {

        console.error("Chat action failed", error);

        if (error instanceof TypeError) {
            status.textContent = t.connectionError;
        } else if (error instanceof SyntaxError) {
            status.textContent = t.genericError;
        } else {
            status.textContent = error.message;
        }

    } finally {

        setBusy(false);

        input.focus();
    }
}


async function streamResponse(response, onChunk) {

    if (!response.body) {
        throw new Error(t.streamStartError);
    }

    const reader = response.body.getReader(); // Akışı okur.
    const decoder = new TextDecoder("utf-8"); // Byte verilerini metne dönüştürür.

    let buffer = "";
    let completed = false;

    try {

        while (true) {

            const { done, value } = await reader.read();

            if (done) {
                buffer += decoder.decode();
            } else {
                buffer += decoder.decode(value, {
                    stream: true
                });
            }

            const events = buffer.split(/\r?\n\r?\n/);

            buffer = events.pop() || "";

            for (const event of events) {

                let eventType = "message";
                const dataLines = [];

                for (const line of event.split(/\r?\n/)) {

                    if (line.startsWith("event:")) {
                        eventType = line.slice(6).trim();
                    }

                    if (line.startsWith("data:")) {
                        dataLines.push(line.slice(5).trimStart());
                    }
                }

                if (dataLines.length === 0) continue;

                const data = JSON.parse(dataLines.join("\n"));

                if (eventType === "chunk") {
                    onChunk(data.content);
                }

                if (eventType === "error") {
                    throw new Error(t.streamError);
                }

                if (eventType === "done") {
                    completed = true;
                }
            }

            if (done) break;
        }

        if (!completed) {
            throw new Error(t.streamInterrupted);
        }

    } finally {

        await reader.cancel().catch(() => {});
        reader.releaseLock();
    }
}


form.addEventListener("submit", event => {

    event.preventDefault();

    const message = input.value.trim();

    if (!message || !activeSessionId || busy) return;

    runAction(async () => {

        addMessage(message, "user");

        input.value = "";

        const assistantMessage = addMessage("", "assistant");

        let fullAnswer = "";

        status.textContent = t.preparing; // Hazırlanıyor mesajını çevirir.

        try {

            const response = await fetch(form.action, {

                method: form.method,

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    session_id: activeSessionId,
                    message: message
                })
            });

            if (!response.ok) {
                throw new Error(getApiError(response));
            }

            await streamResponse(response, chunk => {

                fullAnswer += chunk;

                assistantMessage.textContent = fullAnswer;

                status.textContent = t.writing; // Streaming durumunu çevirir.

                scrollBottom();
            });

            renderMarkdown(assistantMessage, fullAnswer);

        } catch (error) {

            assistantMessage.textContent =
                fullAnswer || t.noResponse;

            throw error;
        }

        status.textContent = "";

        await loadSessions();
    });
});


newChatButton.addEventListener("click", () => {

    runAction(createSession);
});


runAction(async () => {

    const sessions = await loadSessions();

    if (sessions.length > 0) {
        await openSession(sessions[0].id);
    } else {
        await createSession();
    }
});