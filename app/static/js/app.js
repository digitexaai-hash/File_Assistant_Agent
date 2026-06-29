document.addEventListener("DOMContentLoaded", () => {
    const dropZone = document.getElementById("dropZone");
    const fileInput = document.getElementById("fileInput");
    const uploadProgress = document.getElementById("uploadProgress");
    const fileList = document.getElementById("fileList");
    const fileCount = document.getElementById("fileCount");
    const chatFeed = document.getElementById("chatFeed");
    const chatForm = document.getElementById("chatForm");
    const chatInput = document.getElementById("chatInput");
    const sendBtn = document.getElementById("sendBtn");
    const suggestionsBar = document.getElementById("suggestionsBar");

    let loadedFiles = [];

    // Markdown Configuration
    marked.setOptions({
        highlight: function(code, lang) {
            if (lang && hljs.getLanguage(lang)) {
                return hljs.highlight(code, { language: lang }).value;
            }
            return hljs.highlightAuto(code).value;
        },
        breaks: true
    });

    // File Drag & Drop
    dropZone.addEventListener("click", () => fileInput.click());
    
    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("dragover");
    });

    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("dragover");
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("dragover");
        if (e.dataTransfer.files.length > 0) {
            handleFilesUpload(e.dataTransfer.files);
        }
    });

    fileInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) {
            handleFilesUpload(e.target.files);
        }
    });

    // Auto-resize chat input & toggle send button
    chatInput.addEventListener("input", () => {
        chatInput.style.height = "auto";
        chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + "px";
        sendBtn.disabled = !chatInput.value.trim() || loadedFiles.length === 0;
    });

    chatInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            if (!sendBtn.disabled) {
                chatForm.dispatchEvent(new Event("submit"));
            }
        }
    });

    // Handle File Upload API
    async function handleFilesUpload(files) {
        const formData = new FormData();
        for (let i = 0; i < files.length; i++) {
            formData.append("files", files[i]);
        }

        uploadProgress.classList.remove("hidden");

        try {
            const response = await fetch("/api/upload", {
                method: "POST",
                body: formData
            });
            const data = await response.json();
            if (data.active_files) {
                renderFileList(data.active_files);
            }
        } catch (error) {
            console.error("Upload error:", error);
            alert("Error uploading files: " + error.message);
        } finally {
            uploadProgress.classList.add("hidden");
            fileInput.value = "";
        }
    }

    // Fetch Loaded Files
    async function fetchFiles() {
        try {
            const response = await fetch("/api/files");
            const data = await response.json();
            renderFileList(data.files || []);
        } catch (error) {
            console.error("Error fetching files:", error);
        }
    }

    // Render File List in Sidebar
    function renderFileList(files) {
        loadedFiles = files;
        fileCount.textContent = files.length;
        fileList.innerHTML = "";

        if (files.length === 0) {
            fileList.innerHTML = `
                <div class="empty-files">
                    <i class="fa-regular fa-folder-open"></i>
                    <p>No documents loaded. Upload files to get started.</p>
                </div>
            `;
            suggestionsBar.classList.add("hidden");
            sendBtn.disabled = true;
            return;
        }

        suggestionsBar.classList.remove("hidden");
        sendBtn.disabled = !chatInput.value.trim();

        files.forEach(file => {
            const card = document.createElement("div");
            card.className = "file-card";
            
            const iconClass = getFileIconClass(file.file_type);
            const sizeFormatted = formatBytes(file.file_size_bytes);

            card.innerHTML = `
                <div class="file-info">
                    <i class="fa-solid ${iconClass} file-icon ${file.file_type}"></i>
                    <div class="file-details">
                        <div class="file-name" title="${file.filename}">${file.filename}</div>
                        <div class="file-meta">${file.file_type} • ${sizeFormatted}</div>
                    </div>
                </div>
                <button class="delete-btn" title="Remove Document" data-id="${file.id}">
                    <i class="fa-solid fa-trash-can"></i>
                </button>
            `;

            card.querySelector(".delete-btn").addEventListener("click", (e) => {
                e.stopPropagation();
                deleteFile(file.id);
            });

            fileList.appendChild(card);
        });
    }

    async function deleteFile(fileId) {
        try {
            const response = await fetch(`/api/files/${fileId}`, { method: "DELETE" });
            const data = await response.json();
            renderFileList(data.active_files || []);
        } catch (error) {
            console.error("Error deleting file:", error);
        }
    }

    function getFileIconClass(type) {
        switch(type) {
            case "PDF": return "fa-file-pdf";
            case "DOCX": return "fa-file-word";
            case "TXT":
            case "MD": return "fa-file-lines";
            case "CSV": return "fa-file-csv";
            case "XLSX":
            case "XLS": return "fa-file-excel";
            default: return "fa-file";
        }
    }

    function formatBytes(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
    }

    // Handle Chat Submission
    chatForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const question = chatInput.value.trim();
        if (!question || loadedFiles.length === 0) return;

        // Append User Message
        appendMessage("user", question);
        chatInput.value = "";
        chatInput.style.height = "auto";
        sendBtn.disabled = true;

        // Append Agent Loading Indicator
        const loadingMsgId = appendLoadingMessage();

        try {
            const response = await fetch("/api/query", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    question: question,
                    active_file_ids: loadedFiles.map(f => f.id)
                })
            });

            const data = await response.json();
            removeMessage(loadingMsgId);
            
            appendAgentMessage(data.answer, data.sources_used, data.engine);
        } catch (error) {
            removeMessage(loadingMsgId);
            appendAgentMessage("Error generating response: " + error.message, []);
        }
    });

    window.sendQuickQuery = function(text) {
        chatInput.value = text;
        chatInput.dispatchEvent(new Event("input"));
        chatForm.dispatchEvent(new Event("submit"));
    };

    function appendMessage(sender, text) {
        const msgDiv = document.createElement("div");
        msgDiv.className = `message ${sender}`;
        
        const avatarIcon = sender === "user" ? '<i class="fa-solid fa-user"></i>' : '<i class="fa-solid fa-robot"></i>';
        
        msgDiv.innerHTML = `
            <div class="avatar">${avatarIcon}</div>
            <div class="msg-body">${escapeHtml(text)}</div>
        `;
        
        chatFeed.appendChild(msgDiv);
        chatFeed.scrollTop = chatFeed.scrollHeight;
    }

    function appendAgentMessage(markdownText, sources, engine) {
        const msgDiv = document.createElement("div");
        msgDiv.className = "message agent";
        
        const parsedHtml = marked.parse(markdownText);
        let sourcesHtml = "";
        if (sources && sources.length > 0) {
            sourcesHtml = `<div class="sources-tag"><i class="fa-solid fa-link"></i> Sources: <strong>${sources.join(", ")}</strong> ${engine ? `• <em>(${engine})</em>` : ''}</div>`;
        }

        msgDiv.innerHTML = `
            <div class="avatar"><i class="fa-solid fa-robot"></i></div>
            <div class="msg-body">
                ${parsedHtml}
                ${sourcesHtml}
            </div>
        `;
        
        chatFeed.appendChild(msgDiv);
        chatFeed.scrollTop = chatFeed.scrollHeight;
    }

    function appendLoadingMessage() {
        const id = "loading-" + Date.now();
        const msgDiv = document.createElement("div");
        msgDiv.className = "message agent";
        msgDiv.id = id;
        msgDiv.innerHTML = `
            <div class="avatar"><i class="fa-solid fa-robot"></i></div>
            <div class="msg-body">
                <div class="spinner"></div> <em>Agent is synthesizing multi-document context...</em>
            </div>
        `;
        chatFeed.appendChild(msgDiv);
        chatFeed.scrollTop = chatFeed.scrollHeight;
        return id;
    }

    function removeMessage(id) {
        const el = document.getElementById(id);
        if (el) el.remove();
    }

    function escapeHtml(text) {
        return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    }

    fetchFiles();
});
