const API = '';
let selectedDocId = null;

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

// --- Upload ---

const dropzone = $('#dropzone');
const fileInput = $('#fileInput');

dropzone.addEventListener('click', () => fileInput.click());
dropzone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropzone.classList.add('dragover');
});
dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
dropzone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropzone.classList.remove('dragover');
    if (e.dataTransfer.files.length) uploadFile(e.dataTransfer.files[0]);
});
fileInput.addEventListener('change', () => {
    if (fileInput.files.length) uploadFile(fileInput.files[0]);
});

async function uploadFile(file) {
    const ext = file.name.split('.').pop().toLowerCase();
    if (!['pdf', 'doc', 'docx'].includes(ext)) {
        alert('PDF 또는 DOC/DOCX 파일만 지원됩니다.');
        return;
    }

    const progress = $('#uploadProgress');
    const fill = $('#progressFill');
    const status = $('#uploadStatus');

    progress.hidden = false;
    fill.style.width = '30%';
    status.textContent = '텍스트 추출 중...';

    const formData = new FormData();
    formData.append('file', file);

    try {
        fill.style.width = '60%';
        status.textContent = '임베딩 및 인덱싱 중...';

        const resp = await fetch(`${API}/api/documents/upload`, {
            method: 'POST',
            body: formData,
        });

        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || '업로드 실패');
        }

        const data = await resp.json();
        fill.style.width = '100%';
        status.textContent = `완료: ${data.total_chunks}개 청크 생성`;

        selectDocument(data.document_id);
        loadDocuments();

        setTimeout(() => { progress.hidden = true; fill.style.width = '0%'; }, 2000);
    } catch (e) {
        status.textContent = `오류: ${e.message}`;
        fill.style.width = '0%';
    }

    fileInput.value = '';
}

// --- Documents ---

async function loadDocuments() {
    try {
        const resp = await fetch(`${API}/api/documents/`);
        const docs = await resp.json();
        renderDocuments(docs);
    } catch {
        // ES not available yet
    }
}

function renderDocuments(docs) {
    const list = $('#documentList');
    if (!docs.length) {
        list.innerHTML = '<p class="empty-state">업로드된 문서가 없습니다</p>';
        return;
    }

    list.innerHTML = docs.map(doc => `
        <div class="doc-item ${doc.document_id === selectedDocId ? 'selected' : ''}"
             onclick="selectDocument('${doc.document_id}')">
            <div class="doc-info">
                <div class="doc-name">${escapeHtml(doc.filename)}</div>
                <div class="doc-meta">${doc.total_chunks}개 청크</div>
            </div>
            <div class="doc-actions">
                <button onclick="event.stopPropagation(); deleteDoc('${doc.document_id}')" title="삭제">&times;</button>
            </div>
        </div>
    `).join('');
}

function selectDocument(docId) {
    selectedDocId = docId;
    loadDocuments();

    const docEl = document.querySelector(`.doc-item[onclick*="${docId}"] .doc-name`);
    if (docEl) {
        $('#selectedDoc').hidden = false;
        $('#selectedDocName').textContent = docEl.textContent;
    }
}

function clearDocFilter() {
    selectedDocId = null;
    $('#selectedDoc').hidden = true;
    loadDocuments();
}

async function deleteDoc(docId) {
    if (!confirm('이 문서를 삭제하시겠습니까?')) return;
    await fetch(`${API}/api/documents/${docId}`, { method: 'DELETE' });
    if (selectedDocId === docId) clearDocFilter();
    loadDocuments();
}

// --- Chat ---

const chatForm = $('#chatForm');
const chatInput = $('#chatInput');
const chatMessages = $('#chatMessages');

chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const q = chatInput.value.trim();
    if (!q) return;
    sendMessage(q);
    chatInput.value = '';
});

function askExample(btn) {
    const q = btn.textContent;
    chatInput.value = q;
    sendMessage(q);
}

async function sendMessage(question) {
    const welcome = chatMessages.querySelector('.welcome-message');
    if (welcome) welcome.remove();

    appendMessage('user', question);

    const assistantEl = appendMessage('assistant', '');
    const bubble = assistantEl.querySelector('.message-bubble');
    bubble.innerHTML = '<div class="typing-indicator"><span></span><span></span><span></span></div>';

    const sendBtn = $('#sendBtn');
    sendBtn.disabled = true;

    try {
        const resp = await fetch(`${API}/api/chat/stream`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                question,
                document_id: selectedDocId,
                top_k: 5,
            }),
        });

        const reader = resp.body.getReader();
        const decoder = new TextDecoder();
        let answer = '';
        let sources = [];

        bubble.textContent = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const text = decoder.decode(value);
            const lines = text.split('\n');

            for (const line of lines) {
                if (!line.startsWith('data: ')) continue;
                try {
                    const data = JSON.parse(line.slice(6));
                    if (data.type === 'sources') {
                        sources = data.sources;
                    } else if (data.type === 'token') {
                        answer += data.content;
                        bubble.textContent = answer;
                        chatMessages.scrollTop = chatMessages.scrollHeight;
                    }
                } catch {}
            }
        }

        if (sources.length) {
            const details = document.createElement('details');
            details.className = 'sources-toggle';
            details.innerHTML = `<summary>참조 조항 ${sources.length}건</summary>` +
                sources.map(s => `
                    <div class="source-item">
                        <div class="source-title">${escapeHtml(s.article_title || '(조항 없음)')}</div>
                        <div>${escapeHtml(s.content.substring(0, 200))}${s.content.length > 200 ? '...' : ''}</div>
                        <div class="source-score">유사도: ${(s.score * 100).toFixed(1)}%</div>
                    </div>
                `).join('');
            assistantEl.querySelector('.message-assistant').appendChild(details);
        }
    } catch (e) {
        bubble.textContent = `오류가 발생했습니다: ${e.message}`;
    }

    sendBtn.disabled = false;
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function appendMessage(role, content) {
    const div = document.createElement('div');
    div.className = 'message';
    div.innerHTML = `
        <div class="message-${role}">
            <div class="message-bubble">${escapeHtml(content)}</div>
        </div>
    `;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return div;
}

function escapeHtml(text) {
    const el = document.createElement('span');
    el.textContent = text;
    return el.innerHTML;
}

// Init
loadDocuments();
