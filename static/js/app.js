(() => {
    const state = {
        file: null,
        imageUrl: null,
        customSizes: [],
        lastResult: null
    };

    const $ = (id) => document.getElementById(id);
    const dropzone = $('dropzone');
    const fileInput = $('fileInput');
    const selectBtn = $('selectBtn');
    const filePreview = $('filePreview');
    const previewImg = $('previewImg');
    const previewName = $('previewName');
    const previewSize = $('previewSize');
    const removeFile = $('removeFile');
    const generateBtn = $('generateBtn');
    const resetBtn = $('resetBtn');
    const statusBar = $('statusBar');
    const resultSection = $('resultSection');

    function init() {
        bindDropzone();
        bindForm();
        bindTabs();
        bindActions();
        bindColorSync();
        bindSliderSync();
    }

    function bindDropzone() {
        selectBtn.addEventListener('click', () => fileInput.click());
        dropzone.addEventListener('click', (e) => {
            if (e.target.closest('#selectBtn') || e.target.closest('.file-preview') || e.target.closest('.btn-remove')) return;
            fileInput.click();
        });
        ['dragenter', 'dragover'].forEach(evt => {
            dropzone.addEventListener(evt, (e) => {
                e.preventDefault();
                dropzone.classList.add('dragover');
            });
        });
        ['dragleave', 'drop'].forEach(evt => {
            dropzone.addEventListener(evt, (e) => {
                e.preventDefault();
                dropzone.classList.remove('dragover');
            });
        });
        dropzone.addEventListener('drop', (e) => {
            const files = e.dataTransfer.files;
            if (files && files.length) handleFile(files[0]);
        });
        fileInput.addEventListener('change', (e) => {
            if (e.target.files && e.target.files.length) handleFile(e.target.files[0]);
        });
        removeFile.addEventListener('click', clearFile);
    }

    function handleFile(file) {
        const ext = file.name.split('.').pop().toLowerCase();
        const validExts = ['png','jpg','jpeg','gif','bmp','webp','svg','ico','zip'];
        if (!validExts.includes(ext)) {
            showToast('不支持的文件格式', 'error');
            return;
        }
        state.file = file;
        if (['png','jpg','jpeg','gif','bmp','webp'].includes(ext)) {
            state.imageUrl = URL.createObjectURL(file);
            previewImg.src = state.imageUrl;
        } else {
            previewImg.src = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="8" fill="#6366f1"/><text x="50%" y="55%" font-size="28" fill="white" text-anchor="middle" font-family="Arial">📦</text></svg>');
        }
        previewName.textContent = file.name;
        previewSize.textContent = formatBytes(file.size);
        dropzone.querySelector('.dropzone-content').classList.add('hidden');
        filePreview.classList.remove('hidden');
        generateBtn.disabled = false;
    }

    function clearFile() {
        state.file = null;
        if (state.imageUrl) URL.revokeObjectURL(state.imageUrl);
        state.imageUrl = null;
        fileInput.value = '';
        dropzone.querySelector('.dropzone-content').classList.remove('hidden');
        filePreview.classList.add('hidden');
        generateBtn.disabled = true;
    }

    function formatBytes(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
        return (bytes / 1024 / 1024).toFixed(2) + ' MB';
    }

    function bindForm() {
        $('enableRounded').addEventListener('change', (e) => {
            $('roundedGroup').style.display = e.target.checked ? 'block' : 'none';
        });
        $('enableShadow').addEventListener('change', (e) => {
            $('shadowGroup').style.display = e.target.checked ? 'block' : 'none';
        });
        $('addSizeBtn').addEventListener('click', addCustomSize);
    }

    function bindSliderSync() {
        const sliders = [
            ['cornerRadius', 'cornerRadiusVal', 'px'],
            ['shadowOffsetX', 'shadowOffsetXVal', 'px'],
            ['shadowOffsetY', 'shadowOffsetYVal', 'px'],
            ['shadowBlur', 'shadowBlurVal', 'px'],
            ['shadowOpacity', 'shadowOpacityVal', '%']
        ];
        sliders.forEach(([sId, vId, unit]) => {
            const s = $(sId);
            const v = $(vId);
            s.addEventListener('input', () => v.textContent = s.value + unit);
        });
    }

    function bindColorSync() {
        const pairs = [
            ['bgColor', 'bgColorHex'],
            ['shadowColor', 'shadowColorHex'],
            ['themeColor', 'themeColorHex'],
            ['manifestBg', 'manifestBgHex'],
            ['tileColor', 'tileColorHex']
        ];
        pairs.forEach(([cId, hId]) => {
            const c = $(cId);
            const h = $(hId);
            c.addEventListener('input', () => h.value = c.value);
            h.addEventListener('input', () => {
                if (/^#[0-9a-fA-F]{6}$/.test(h.value)) c.value = h.value;
            });
        });
    }

    function addCustomSize() {
        const size = parseInt($('newSize').value);
        const format = $('newFormat').value;
        const name = $('newName').value.trim();
        if (!size || size < 1 || size > 4096) {
            showToast('请输入有效尺寸 (1-4096)', 'error');
            return;
        }
        const item = { size, format, name: name || `custom-${size}x${size}` };
        state.customSizes.push(item);
        renderCustomSizes();
        $('newSize').value = '';
        $('newName').value = '';
        showToast(`已添加 ${size}x${size} ${format.toUpperCase()}`, 'success');
    }

    function removeCustomSize(idx) {
        state.customSizes.splice(idx, 1);
        renderCustomSizes();
    }

    function renderCustomSizes() {
        const c = $('customSizes');
        if (state.customSizes.length === 0) {
            c.innerHTML = '<p style="color:#94a3b8;font-size:0.85rem;padding:12px;text-align:center;">暂无自定义尺寸，可在下方添加</p>';
            return;
        }
        c.innerHTML = state.customSizes.map((s, i) => `
            <div class="size-item">
                <div class="size-info">
                    <span>${s.name}</span> (${s.size}x${s.size} · ${s.format.toUpperCase()})
                </div>
                <button type="button" class="btn btn-small btn-danger" onclick="window.__removeSize(${i})">删除</button>
            </div>
        `).join('');
    }

    window.__removeSize = removeCustomSize;

    function getOptions() {
        const opts = {};
        if ($('baseName').value.trim()) opts.base_name = $('baseName').value.trim();
        if ($('appName').value.trim()) opts.app_name = $('appName').value.trim();
        const transBg = $('transparentBg').checked;
        if (!transBg && $('bgColorHex').value) opts.background = $('bgColorHex').value;
        if ($('enableRounded').checked) {
            opts.rounded_corners = true;
            opts.corner_radius = parseInt($('cornerRadius').value);
        }
        if ($('enableShadow').checked) {
            opts.shadow = true;
            opts.shadow_color = $('shadowColorHex').value;
            opts.shadow_offset_x = parseInt($('shadowOffsetX').value);
            opts.shadow_offset_y = parseInt($('shadowOffsetY').value);
            opts.shadow_blur = parseInt($('shadowBlur').value);
            opts.shadow_opacity = parseInt($('shadowOpacity').value) / 100;
        }
        opts.theme_color = $('themeColorHex').value;
        opts.manifest_bg = $('manifestBgHex').value;
        opts.tile_color = $('tileColorHex').value;
        if (state.customSizes.length) opts.custom_sizes = state.customSizes;
        const excluded = Array.from(document.querySelectorAll('.exclude:checked')).map(x => x.value);
        if (excluded.length) {
            opts.excluded = excluded;
            opts.exclude_standard = true;
        }
        return opts;
    }

    function bindActions() {
        generateBtn.addEventListener('click', generate);
        resetBtn.addEventListener('click', resetAll);
        $('copySnippet').addEventListener('click', () => copy($('snippetCode').textContent));
        $('copyManifest').addEventListener('click', () => copy($('manifestCode').textContent));
        $('copyBc').addEventListener('click', () => copy($('bcCode').textContent));
    }

    async function generate() {
        if (!state.file) return;
        setStatus('正在处理图片...', 'loading');
        generateBtn.disabled = true;
        const fd = new FormData();
        fd.append('file', state.file);
        const opts = getOptions();
        Object.entries(opts).forEach(([k, v]) => {
            if (typeof v === 'object') {
                fd.append(k, JSON.stringify(v));
            } else {
                fd.append(k, String(v));
            }
        });
        try {
            const r = await fetch('/api/upload', { method: 'POST', body: fd });
            const data = await r.json();
            if (!r.ok || !data.success) throw new Error(data.error || '处理失败');
            if (data.batch) {
                renderBatchResults(data);
            } else {
                state.lastResult = data.data;
                renderResults(data.data);
            }
            setStatus(data.data && data.data.cached ? '缓存命中！处理完成' : '处理完成！', 'success');
            showToast('处理完成！', 'success');
            resultSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        } catch (e) {
            console.error(e);
            setStatus('处理失败: ' + e.message, 'error');
            showToast('处理失败: ' + e.message, 'error');
        } finally {
            generateBtn.disabled = false;
        }
    }

    function renderBatchResults(data) {
        document.getElementById('batchSection').classList.remove('hidden');
        resultSection.classList.remove('hidden');
        $('cachedBadge').classList.add('hidden');
        if (data.batch_download) {
            $('batchDownload').href = data.batch_download;
            $('batchDownload').style.display = '';
        } else {
            $('batchDownload').style.display = 'none';
        }
        const c = $('batchResults');
        c.innerHTML = data.results.map(item => {
            if (item.error) {
                return `<div class="batch-item"><div class="batch-item-source">❌ ${item.source_name}</div><div class="batch-item-error">${item.error}</div></div>`;
            }
            const icons = Object.entries(item.preview_urls || {}).slice(0, 8).map(([n, u]) =>
                `<div class="batch-item-icon"><img src="${u}" alt="${n}" title="${n}"></div>`
            ).join('');
            return `<div class="batch-item"><div class="batch-item-source">✅ ${item.source_name}</div><div class="batch-item-icons">${icons}</div></div>`;
        }).join('');
    }

    function renderResults(data) {
        resultSection.classList.remove('hidden');
        document.getElementById('batchSection').classList.add('hidden');
        if (data.cached) $('cachedBadge').classList.remove('hidden');
        else $('cachedBadge').classList.add('hidden');
        $('downloadAll').href = data.download_url;
        renderDevicePreviews(data.preview_urls);
        renderGallery(data);
        renderFileTable(data);
        renderCodeSnippets(data);
    }

    function renderDevicePreviews(urls) {
        const setImg = (id, url) => {
            const el = $(id);
            if (!el) return;
            el.innerHTML = '';
            if (url) {
                const img = document.createElement('img');
                img.src = url;
                img.alt = '';
                el.appendChild(img);
            }
        };
        setImg('browserFavicon', urls['favicon.ico'] || Object.values(urls)[0]);
        setImg('iosIcon', urls['apple-touch-icon.png'] || Object.values(urls).find(u => u.includes('180')) || Object.values(urls)[0]);
        setImg('androidIcon', urls['android-chrome-192x192.png'] || Object.values(urls).find(u => u.includes('192')) || Object.values(urls)[0]);
        const tileEl = document.querySelector('#tileIcon .tile-content');
        if (tileEl) {
            tileEl.innerHTML = '';
            const tileUrl = urls['mstile-150x150.png'] || Object.values(urls)[0];
            if (tileUrl) {
                const img = document.createElement('img');
                img.src = tileUrl;
                tileEl.appendChild(img);
            }
        }
    }

    function renderGallery(data) {
        const c = $('iconGallery');
        const items = (data.icon_info || []).map(info => {
            const url = data.preview_urls[info.name];
            return `<div class="gallery-item" title="${info.name}">
                <div class="gallery-icon">${url ? `<img src="${url}" alt="${info.name}">` : `<span style="color:#94a3b8">📄</span>`}</div>
                <div class="gallery-name">${info.name}</div>
                <div class="gallery-size">${info.size}</div>
            </div>`;
        }).join('');
        c.innerHTML = items;
    }

    function renderFileTable(data) {
        const c = $('fileTableBody');
        const sizeMap = {};
        (data.icon_info || []).forEach(i => sizeMap[i.name] = i.size);
        const rows = (data.files || []).map(name => {
            const url = data.preview_urls[name];
            const size = sizeMap[name] || '-';
            const download = `/api/download/file/${data.img_hash}/${data.params_key}/${name}`;
            return `<tr>
                <td><strong>${name}</strong></td>
                <td>${size}</td>
                <td><div class="file-preview-cell">${url ? `<img src="${url}">` : '📄'}</div></td>
                <td><a class="btn btn-small btn-primary" href="${download}" download>下载</a></td>
            </tr>`;
        }).join('');
        c.innerHTML = rows;
    }

    function renderCodeSnippets(data) {
        $('snippetCode').textContent = data.html_snippet || '';
        $('manifestCode').textContent = JSON.stringify(data.manifest, null, 2);
        fetchBrowserconfig(data);
    }

    async function fetchBrowserconfig(data) {
        try {
            const r = await fetch(`/api/snippet/${data.img_hash}/${data.params_key}`);
            const snippet = await r.text();
            const bcMatch = data.files && data.files.find(f => f === 'browserconfig.xml');
            if (bcMatch && data.img_hash && data.params_key) {
                const bcPath = `/api/preview/cache/${data.img_hash.slice(0,2)}/${data.img_hash.slice(2,4)}/${data.img_hash}/${data.params_key}/browserconfig.xml`;
                const bcR = await fetch(bcPath);
                const bcText = await bcR.text();
                $('bcCode').textContent = bcText;
            }
        } catch (e) {
            $('bcCode').textContent = '<?xml version="1.0" encoding="utf-8"?>\n<!-- 生成中... -->';
        }
    }

    function bindTabs() {
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const tab = btn.dataset.tab;
                document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b === btn));
                document.querySelectorAll('.tab-content').forEach(c => c.classList.toggle('active', c.dataset.tab === tab));
            });
        });
    }

    function resetAll() {
        clearFile();
        state.customSizes = [];
        renderCustomSizes();
        resultSection.classList.add('hidden');
        statusBar.classList.add('hidden');
        $('baseName').value = 'icon';
        $('appName').value = 'My App';
        $('enableRounded').checked = false;
        $('roundedGroup').style.display = 'none';
        $('cornerRadius').value = 32;
        $('cornerRadiusVal').textContent = '32px';
        $('enableShadow').checked = false;
        $('shadowGroup').style.display = 'none';
        ['bgColor','shadowColor'].forEach(id => {
            if (id === 'bgColor') { $('bgColor').value = '#ffffff'; $('bgColorHex').value = '#ffffff'; $('transparentBg').checked = true; }
            else { $('shadowColor').value = '#000000'; $('shadowColorHex').value = '#000000'; }
        });
        $('themeColor').value = '#2196f3'; $('themeColorHex').value = '#2196f3';
        $('manifestBg').value = '#ffffff'; $('manifestBgHex').value = '#ffffff';
        $('tileColor').value = '#2196f3'; $('tileColorHex').value = '#2196f3';
        document.querySelectorAll('.exclude').forEach(c => c.checked = false);
        showToast('已重置', 'info');
    }

    function setStatus(msg, type = 'loading') {
        statusBar.className = 'status-bar ' + type;
        statusBar.classList.remove('hidden');
        statusBar.textContent = msg;
    }

    async function copy(text) {
        try {
            await navigator.clipboard.writeText(text);
            showToast('已复制到剪贴板', 'success');
        } catch {
            const t = document.createElement('textarea');
            t.value = text;
            document.body.appendChild(t);
            t.select();
            document.execCommand('copy');
            document.body.removeChild(t);
            showToast('已复制', 'success');
        }
    }

    function showToast(msg, type = 'info') {
        const t = $('toast');
        t.textContent = msg;
        t.className = 'toast ' + type;
        t.classList.remove('hidden');
        setTimeout(() => t.classList.add('hidden'), 2500);
    }

    renderCustomSizes();
    init();
})();
