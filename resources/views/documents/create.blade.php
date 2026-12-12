@extends('layouts.app', ['title' => 'Input Dokumen'])

@section('content')
    <style>
        .create-document { max-width: 980px; margin: 0 auto; }
        .create-hero { position: relative; overflow: hidden; margin-bottom: 20px; padding: 30px 32px; border: 0; border-left: 5px solid #B71C1C; border-radius: 24px; background: #D32F2F; color: #FFFFFF; box-shadow: 0 16px 34px rgba(183,28,28,.18); }
        .create-hero::after { content: ''; position: absolute; width: 240px; height: 240px; right: -70px; top: -100px; border-radius: 50%; background: rgba(255,255,255,.09); }
        .create-hero > div { position: relative; z-index: 1; }
        .create-hero .label { color: rgba(255,255,255,.8); }
        .create-hero h2 { margin: 0 0 6px; color: #FFFFFF; font-size: clamp(24px, 3vw, 34px); letter-spacing: -.045em; }
        .create-hero p { margin: 0; color: rgba(255,255,255,.9); line-height: 1.55; }
        .create-card { padding: 26px; border-radius: 20px; box-shadow: 0 10px 28px rgba(10,40,74,.07); }
        .create-card-head { display: flex; align-items: center; gap: 12px; margin-bottom: 24px; padding-bottom: 16px; border-bottom: 1px solid var(--line); }
        .create-card-head .panel-icon { display: inline-flex; align-items: center; justify-content: center; width: 38px; height: 38px; border-radius: 11px; color: var(--primary); background: var(--primary-soft); }
        .create-card-head svg { width: 19px; height: 19px; }
        .create-card-head h3 { margin: 0; font-size: 19px; }
        .create-card-head p { margin: 3px 0 0; color: var(--muted); font-size: 13px; }
        .create-form { gap: 0; }
        .create-sender-unit { margin: -6px 0 24px; padding-bottom: 16px; border-bottom: 1px solid var(--line); }
        .create-sender-unit label { display: inline; margin: 0 5px 0 0; color: var(--text); font-size: 12px; font-weight: 700; }
        .create-sender-unit .sender-unit-value { display: inline; width: auto; min-height: 0; padding: 0; border: 0; background: transparent; color: var(--primary); font-size: 14px; font-weight: 700; white-space: normal; overflow: visible; overflow-wrap: anywhere; }
        .create-sender-unit .compact-select-trigger { min-height: 0; width: auto; padding: 0; border: 0; border-radius: 0; background: transparent; color: var(--primary); font-weight: 700; }
        .create-sender-unit .compact-select-trigger:focus { box-shadow: none; }
        .create-sender-unit .compact-select-trigger svg { margin-left: 6px; }
        .create-sender-unit .create-help { margin-top: 4px; }
        .create-fields { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px 20px; }
        .create-field { min-width: 0; }
        .create-field.full { grid-column: 1 / -1; }
        .create-field label { display: block; margin-bottom: 7px; color: var(--text); font-size: 12px; font-weight: 700; }
        .create-field input, .create-field select, .create-field textarea { border-color: #d4d4d4; border-radius: 10px; }
        .create-field input:focus, .create-field select:focus, .create-field textarea:focus { border-color: #D32F2F; box-shadow: 0 0 0 4px rgba(211,47,47,.12); }
        .compact-select { position: relative; }
        .compact-select-trigger { display: flex; align-items: center; justify-content: space-between; width: 100%; min-height: 44px; padding: 10px 14px; border: 1px solid #d4d4d4; border-radius: 14px; background: #F6F7F9; color: var(--text); font: inherit; font-size: 14px; text-align: left; cursor: pointer; }
        .compact-select-trigger:focus { outline: none; border-color: var(--primary); box-shadow: 0 0 0 4px rgba(220,31,43,.12); }
        .compact-select-trigger svg { width: 17px; height: 17px; color: var(--muted); }
        .compact-select-options { position: absolute; top: calc(100% + 6px); left: 0; right: 0; z-index: 20; display: none; max-height: 220px; overflow-y: auto; padding: 6px; border: 1px solid var(--line); border-radius: 14px; background: #fff; box-shadow: 0 12px 28px rgba(17,24,39,.14); }
        .compact-select.is-open .compact-select-options { display: grid; gap: 2px; }
        .compact-select-option { padding: 10px 12px; border: 0; border-radius: 10px; background: transparent; color: var(--text); font: inherit; font-size: 14px; text-align: left; cursor: pointer; }
        .compact-select-option:hover, .compact-select-option.is-selected { background: var(--primary-soft); color: var(--primary); }
        .create-field input[readonly] { background: #f5f5f5; color: var(--muted); cursor: not-allowed; }
        .create-field textarea { min-height: 120px; }
        .create-help { margin-top: 5px; color: var(--muted); font-size: 12px; }
        .create-actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 24px; padding-top: 18px; border-top: 1px solid var(--line); }
        .create-actions .button { min-width: 140px; }
        .create-field .errors { margin: 5px 0 0; padding: 0; border: 0; background: transparent; box-shadow: none; color: var(--danger); font-size: 12px; }
        .ai-panel { margin-top: 12px; padding: 12px 14px; border: 1px solid var(--line); border-radius: 12px; background: #F9FAFB; font-size: 13px; }
        .ai-panel select { width: 100%; margin-top: 4px; }
        .ai-source { margin-bottom: 10px; }
        .ai-source label { font-size: 12px; font-weight: 700; }
        .ai-status { display: flex; align-items: center; gap: 8px; color: var(--muted); }
        .ai-status.is-error { color: var(--danger); }
        .ai-status.is-ok { color: #15803D; }
        .ai-spinner { width: 14px; height: 14px; border: 2px solid var(--line); border-top-color: var(--primary); border-radius: 50%; animation: ai-spin .8s linear infinite; flex: none; }
        @keyframes ai-spin { to { transform: rotate(360deg); } }
        .create-form .text-danger { display: block; margin-top: 5px; color: var(--danger, #B91C1C); font-size: 12px; font-weight: 600; }
        .create-form label .text-danger { display: inline; margin: 0; }
        .form-error-summary { margin-bottom: 18px; padding: 14px 16px; border: 1px solid #F4C2C2; border-left: 4px solid #DC1F2B; border-radius: 12px; background: #FDECEC; color: #9B1C1C; font-size: 13px; }
        .form-error-summary strong { display: block; margin-bottom: 6px; font-size: 14px; }
        .form-error-summary ul { margin: 0; padding-left: 18px; }
        .create-field.has-error input, .create-field.has-error .compact-select-trigger { border-color: #DC1F2B !important; }
        .ai-classification { margin-top: 10px; padding-top: 10px; border-top: 1px dashed var(--line); }
        .ai-classification .ai-conf { font-weight: 700; color: var(--text); }
        .ai-classification .ai-warn { margin-top: 6px; color: #B45309; }
        .ai-topk { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
        .ai-topk button { padding: 4px 10px; border: 1px solid var(--line); border-radius: 999px; background: #fff; font: inherit; font-size: 12px; cursor: pointer; }
        .ai-topk button:hover { border-color: var(--primary); color: var(--primary); }
        .create-field.is-ai-filled input, .create-field.is-ai-filled .compact-select-trigger { border-color: #7DD3FC; background: #F0F9FF; }
        .ai-hint { margin-top: 5px; color: var(--muted); font-size: 12px; }
        .ai-hint.is-warn { color: #B45309; }
        .ai-hint button { margin-left: 4px; padding: 0; border: 0; background: none; color: var(--primary); font: inherit; font-weight: 700; text-decoration: underline; cursor: pointer; }
        /* Preview lampiran di samping form */
        .create-document.has-preview { max-width: 1480px; }
        .create-layout { display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px; align-items: stretch; }
        .create-document.has-preview .create-layout { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
        /* Tidak sticky: ikut ter-scroll bersama halaman, tingginya mengikuti kartu form. */
        .preview-card { display: flex; flex-direction: column; min-height: 480px; padding: 16px; border-radius: 20px; box-shadow: 0 10px 28px rgba(10,40,74,.07); }
        .preview-card[hidden] { display: none; }
        .preview-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 10px; }
        .preview-head h3 { margin: 0; font-size: 15px; }
        .preview-head a { flex: none; color: var(--primary); font-size: 12px; font-weight: 700; }
        .preview-tabs { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
        .preview-tabs[hidden] { display: none; }
        .preview-tabs button { max-width: 220px; padding: 4px 10px; overflow: hidden; border: 1px solid var(--line); border-radius: 999px; background: #fff; font: inherit; font-size: 12px; text-overflow: ellipsis; white-space: nowrap; cursor: pointer; }
        .preview-tabs button.is-active { border-color: var(--primary); background: var(--primary-soft); color: var(--primary); font-weight: 700; }
        .preview-body { flex: 1; min-height: 0; overflow: auto; border: 1px solid var(--line); border-radius: 12px; background: #F3F4F6; }
        .preview-body iframe { display: block; width: 100%; height: 100%; border: 0; }
        .preview-body img { display: block; max-width: 100%; margin: 0 auto; }
        .preview-empty { display: flex; align-items: center; justify-content: center; height: 100%; padding: 20px; color: var(--muted); font-size: 13px; text-align: center; }
        @media (max-width: 1100px) {
            .create-document.has-preview .create-layout { grid-template-columns: minmax(0, 1fr); }
            .preview-card { height: 75vh; }
        }
        @media (max-width: 640px) {
            .create-hero { padding: 20px; }
            .create-card { padding: 20px; }
            .create-fields { grid-template-columns: 1fr; gap: 16px; }
            .create-field.full { grid-column: auto; }
            .create-actions .button { width: 100%; }
        }
    </style>

    <div class="create-document" id="createDocument">
        <div class="create-hero">
            <div>
                <div class="label">Dokumen</div>
                <h2>Input Dokumen</h2>
                <p>Tambahkan dokumen baru ke dalam monitoring.</p>
            </div>
        </div>

        <div class="create-layout">
        <div class="card create-card">
            <div class="create-card-head">
                <span class="panel-icon" aria-hidden="true">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M12 5v14"></path><path d="M5 12h14"></path><rect x="4" y="4" width="16" height="16" rx="3"></rect>
                    </svg>
                </span>
                <div>
                    <h3>Informasi Dokumen</h3>
                    <p>Lengkapi data dokumen dan file pendukungnya.</p>
                </div>
            </div>

            <form action="{{ route('documents.store') }}" method="POST" enctype="multipart/form-data" class="create-form" novalidate>
                 @csrf

                <div class="form-error-summary" id="formErrorSummary" role="alert" tabindex="-1" @if (! $errors->any()) hidden @endif>
                    <strong>Dokumen belum tersimpan.</strong>
                    <ul>
                        @foreach ($errors->all() as $error)
                            <li>{{ $error }}</li>
                        @endforeach
                    </ul>
                    @if ($errors->any())
                        <div style="margin-top: 6px;">Perbaiki isian di atas, lalu <b>pilih ulang file attachment</b> sebelum menyimpan (file tidak ikut tersimpan saat validasi gagal).</div>
                    @endif
                </div>

                <div class="create-sender-unit">
                    <label for="sender_unit_id">Unit Pengirim</label>
                    @if ($userUnit)
                        <input type="hidden" id="sender_unit_id" name="sender_unit_id" value="{{ $userUnit->id }}">
                        <span class="sender-unit-value">{{ $userUnit->name }}</span>
                    @else
                        <input type="hidden" id="sender_unit_id" name="sender_unit_id" value="{{ old('sender_unit_id') }}">
                        <div class="compact-select" data-compact-select data-input-id="sender_unit_id">
                            <button type="button" class="compact-select-trigger" aria-haspopup="listbox" aria-expanded="false">
                                <span data-select-label>{{ old('sender_unit_id') ? $units->firstWhere('id', old('sender_unit_id'))?->name : 'Pilih unit' }}</span>
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg>
                            </button>
                            <div class="compact-select-options" role="listbox">
                                <button type="button" class="compact-select-option {{ old('sender_unit_id') ? '' : 'is-selected' }}" data-value="" role="option">Pilih unit</button>
                            @foreach ($units as $unit)
                                <button type="button" class="compact-select-option {{ old('sender_unit_id') == $unit->id ? 'is-selected' : '' }}" data-value="{{ $unit->id }}" role="option">{{ $unit->name }}</button>
                            @endforeach
                            </div>
                        </div>
                        @error('sender_unit_id') <span class="text-danger">{{ $message }}</span> @enderror
                    @endif
                </div>

                <div class="create-fields">
                    <div class="create-field full">
                        <label for="attachments">Attachment <span class="text-danger">*</span></label>
                        <input id="attachments" type="file" name="attachments[]" multiple required>
                        <div class="create-help">Multi-file, maksimal 10 MB per file. File PDF/JPG/PNG akan dibaca otomatis oleh AI untuk mengisi formulir.</div>
                        @error('attachments') <span class="text-danger">{{ $message }}</span> @enderror
                        @error('attachments.*') <span class="text-danger">{{ $message }}</span> @enderror

                        <div class="ai-panel" id="aiPanel" hidden aria-live="polite">
                            <div class="ai-source" id="aiSourceWrap" hidden>
                                <label for="aiSource">Dokumen utama untuk dibaca AI</label>
                                <select id="aiSource"></select>
                            </div>
                            <div class="ai-status" id="aiStatus"></div>
                            <div class="ai-classification" id="aiClassification" hidden></div>
                        </div>
                    </div>

                    <div class="create-field" data-ai-field="nomor_dokumen">
                        <label for="document_number">Nomor Dokumen <span class="text-danger">*</span></label>
                        <input id="document_number" name="document_number" value="{{ old('document_number') }}" maxlength="255" required>
                        <div class="ai-hint" hidden></div>
                        @error('document_number') <span class="text-danger">{{ $message }}</span> @enderror
                    </div>

                    <div class="create-field" data-ai-field="tanggal">
                        <label for="document_date">Tanggal Dokumen</label>
                        <input id="document_date" type="date" name="document_date" value="{{ old('document_date') }}" autocomplete="off">
                        <div class="ai-hint" hidden></div>
                        @error('document_date') <span class="text-danger">{{ $message }}</span> @enderror
                    </div>

                    <div class="create-field">
                        <label for="received_at">Tanggal Masuk</label>
                        <input id="received_at" type="datetime-local" name="received_at" value="{{ old('received_at') }}" autocomplete="off">
                        <div class="create-help">Terisi otomatis saat file dipilih dan bisa diubah. Jika dikosongkan, dipakai waktu saat dokumen berhasil disimpan.</div>
                        @error('received_at') <span class="text-danger">{{ $message }}</span> @enderror
                    </div>

                    <div class="create-field full" data-ai-field="perihal">
                        <label for="subject">Perihal <span class="text-danger">*</span></label>
                        <input id="subject" name="subject" value="{{ old('subject') }}" maxlength="255" required>
                        <div class="ai-hint" hidden></div>
                        @error('subject') <span class="text-danger">{{ $message }}</span> @enderror
                    </div>

                    <div class="create-field" data-ai-field="jenis">
                        <label for="document_type_id">Jenis Dokumen <span class="text-danger">*</span></label>
                        <input type="hidden" id="document_type_id" name="document_type_id" value="{{ old('document_type_id') }}">
                        <div class="compact-select" data-compact-select data-input-id="document_type_id">
                            <button type="button" class="compact-select-trigger" aria-haspopup="listbox" aria-expanded="false">
                                <span data-select-label>{{ old('document_type_id') ? $documentTypes->firstWhere('id', old('document_type_id'))?->name : 'Pilih jenis dokumen' }}</span>
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg>
                            </button>
                            <div class="compact-select-options" role="listbox">
                                <button type="button" class="compact-select-option {{ old('document_type_id') ? '' : 'is-selected' }}" data-value="" role="option">Pilih jenis dokumen</button>
                            @foreach ($documentTypes as $documentType)
                                <button type="button" class="compact-select-option {{ old('document_type_id') == $documentType->id ? 'is-selected' : '' }}" data-value="{{ $documentType->id }}" role="option">{{ $documentType->name }}</button>
                            @endforeach
                            </div>
                        </div>
                        <div class="ai-hint" hidden></div>
                        @error('document_type_id') <span class="text-danger">{{ $message }}</span> @enderror
                    </div>

                    <div class="create-field">
                        <label for="initial_pic">PIC Awal <span class="text-danger">*</span></label>
                        <input id="initial_pic" name="initial_pic" value="{{ old('initial_pic') }}" required>
                        @error('initial_pic') <span class="text-danger">{{ $message }}</span> @enderror
                    </div>

                    <div class="create-field full">
                        <label for="notes">Catatan</label>
                        <textarea id="notes" name="notes">{{ old('notes') }}</textarea>
                        @error('notes') <span class="text-danger">{{ $message }}</span> @enderror
                    </div>
                </div>

                <div class="create-actions">
                    <button class="button" type="submit">Simpan Dokumen</button>
                    <a class="button secondary" href="{{ route('documents.index') }}">Kembali</a>
                </div>
            </form>
        </div>

        <aside class="card preview-card" id="previewCard" hidden aria-label="Preview lampiran">
            <div class="preview-head">
                <h3>Preview Dokumen</h3>
                <a id="previewOpen" href="#" target="_blank" rel="noopener">Buka di tab baru</a>
            </div>
            <div class="preview-tabs" id="previewTabs" hidden></div>
            <div class="preview-body" id="previewBody"></div>
        </aside>
        </div>
    </div>
@endsection

@push('scripts')
<script>
    // Validasi sebelum kirim: tampilkan semua field yang belum lengkap dengan jelas
    // (Jenis Dokumen adalah input hidden sehingga tidak dicek browser).
    (() => {
        const form = document.querySelector('.create-form');
        const summary = document.getElementById('formErrorSummary');
        const submitBtn = form.querySelector('.create-actions button[type="submit"]');
        const senderUnitPicker = document.querySelector('[data-input-id="sender_unit_id"]');
        const checks = [
            ...(senderUnitPicker ? [['sender_unit_id', 'Unit pengirim wajib dipilih.', (el) => el.value !== '']] : []),
            ['attachments', 'Attachment wajib dipilih.', (el) => el.files && el.files.length > 0],
            ['document_number', 'Nomor dokumen wajib diisi (tidak ditemukan otomatis oleh AI, silakan isi manual).', (el) => el.value.trim() !== ''],
            ['subject', 'Perihal wajib diisi.', (el) => el.value.trim() !== ''],
            ['document_type_id', 'Jenis dokumen wajib dipilih.', (el) => el.value !== ''],
            ['initial_pic', 'PIC awal wajib diisi.', (el) => el.value.trim() !== ''],
        ];

        form.addEventListener('submit', (event) => {
            const missing = [];
            form.querySelectorAll('.create-field.has-error').forEach((el) => el.classList.remove('has-error'));
            checks.forEach(([id, message, ok]) => {
                const el = document.getElementById(id);
                if (el && !ok(el)) {
                    missing.push(message);
                    el.closest('.create-field')?.classList.add('has-error');
                }
            });

            if (missing.length) {
                event.preventDefault();
                summary.innerHTML = '<strong>Dokumen belum tersimpan. Lengkapi isian berikut:</strong>';
                const list = document.createElement('ul');
                missing.forEach((text) => { const li = document.createElement('li'); li.textContent = text; list.append(li); });
                summary.append(list);
                summary.hidden = false;
                summary.scrollIntoView({ behavior: 'smooth', block: 'center' });
                summary.focus({ preventScroll: true });
                return;
            }

            // Cegah klik ganda selama upload berlangsung.
            submitBtn.disabled = true;
            submitBtn.textContent = 'Menyimpan…';
        });

        // Tombol aktif lagi bila halaman dibuka ulang lewat tombol Back browser.
        window.addEventListener('pageshow', () => { submitBtn.disabled = false; submitBtn.textContent = 'Simpan Dokumen'; });

        if (!summary.hidden) summary.scrollIntoView({ block: 'center' });
    })();

    document.querySelectorAll('[data-compact-select]').forEach((select) => {
        const trigger = select.querySelector('.compact-select-trigger');
        const input = document.getElementById(select.dataset.inputId);
        const label = select.querySelector('[data-select-label]');

        select.querySelectorAll('[role="option"]').forEach((option) => {
            option.addEventListener('click', () => {
                input.value = option.dataset.value;
                label.textContent = option.textContent.trim();
                select.querySelectorAll('[role="option"]').forEach((item) => item.classList.remove('is-selected'));
                option.classList.add('is-selected');
                select.classList.remove('is-open');
                trigger.setAttribute('aria-expanded', 'false');
            });
        });

        trigger.addEventListener('click', () => {
            const isOpen = select.classList.toggle('is-open');
            trigger.setAttribute('aria-expanded', String(isOpen));
        });

        document.addEventListener('click', (event) => {
            if (!select.contains(event.target)) {
                select.classList.remove('is-open');
                trigger.setAttribute('aria-expanded', 'false');
            }
        });
    });

    // ===== Auto-fill berbasis AI (OCR + IndoBERT), lihat docs/PRD.md =====
    // AI hanya MENGUSULKAN. Semua field tetap bisa diedit, dan penyimpanan tetap
    // lewat tombol "Simpan Dokumen" (alur store yang sudah ada).
    (() => {
        const endpoint = @json(route('documents.ai-extract'));
        const csrf = document.querySelector('.create-form input[name="_token"]').value;
        const fileInput = document.getElementById('attachments');
        const panel = document.getElementById('aiPanel');
        const statusEl = document.getElementById('aiStatus');
        const sourceWrap = document.getElementById('aiSourceWrap');
        const sourceSelect = document.getElementById('aiSource');
        const classEl = document.getElementById('aiClassification');
        const supported = /\.(pdf|jpe?g|png)$/i;
        let requestSeq = 0;

        const fieldMap = {
            nomor_dokumen: document.getElementById('document_number'),
            tanggal: document.getElementById('document_date'),
            perihal: document.getElementById('subject'),
        };
        const fieldBox = (name) => document.querySelector(`[data-ai-field="${name}"]`);
        const typeSelect = document.querySelector('[data-compact-select][data-input-id="document_type_id"]');
        const typeInput = document.getElementById('document_type_id');

        const setStatus = (text, kind = '') => {
            statusEl.className = 'ai-status' + (kind ? ' is-' + kind : '');
            statusEl.innerHTML = kind === 'loading' ? '<span class="ai-spinner" aria-hidden="true"></span>' : '';
            statusEl.append(document.createTextNode(text));
        };

        const markAi = (name, on) => {
            const box = fieldBox(name);
            box.classList.toggle('is-ai-filled', on);
        };

        const setHint = (name, text, { warn = false, applyLabel = null, onApply = null } = {}) => {
            const hint = fieldBox(name).querySelector('.ai-hint');
            hint.textContent = text || '';
            hint.classList.toggle('is-warn', warn);
            hint.hidden = !text;
            if (applyLabel && onApply) {
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.textContent = applyLabel;
                btn.addEventListener('click', () => { onApply(); hint.hidden = true; });
                hint.append(btn);
            }
        };

        const selectType = (id) => {
            const option = typeSelect.querySelector(`[role="option"][data-value="${id}"]`);
            if (option) option.click();
            typeSelect.classList.remove('is-open');
        };

        // File baru (atau dokumen utama diganti) = data baru: kosongkan semua isian
        // agar tidak tercampur dengan data file sebelumnya. Tanggal Masuk diisi ulang
        // oleh skrip preview di bawah.
        const clearForm = () => {
            Object.values(fieldMap).forEach((input) => { input.value = ''; });
            document.getElementById('initial_pic').value = '';
            document.getElementById('notes').value = '';
            selectType('');
        };

        const resetAi = () => {
            ['nomor_dokumen', 'tanggal', 'perihal', 'jenis'].forEach((name) => {
                markAi(name, false);
                setHint(name, '');
            });
            classEl.hidden = true;
            classEl.innerHTML = '';
        };

        // Tanda biru "diisi AI" hilang saat pengguna mengedit field.
        Object.entries(fieldMap).forEach(([name, input]) => {
            input.addEventListener('input', () => markAi(name, false));
        });
        typeSelect.querySelectorAll('[role="option"]').forEach((option) => {
            option.addEventListener('click', (event) => {
                if (event.isTrusted) markAi('jenis', false);
            });
        });

        const applyField = (name, field) => {
            const input = fieldMap[name];
            if (field.status === 'not_available') {
                setHint(name, 'Tidak ditemukan di dokumen. Silakan isi manual bila ada.');
                return;
            }
            if (field.status !== 'ok' || !field.value) {
                setHint(name, 'Gagal dibaca AI. Silakan isi manual.', { warn: true });
                return;
            }
            const fill = () => { input.value = field.value; markAi(name, true); };
            // Jangan menimpa isian pengguna (PRD FR-4).
            if (input.value.trim() !== '' && input.value !== field.value && !fieldBox(name).classList.contains('is-ai-filled')) {
                setHint(name, `Saran AI: ${field.value}`, { applyLabel: 'Terapkan saran AI', onApply: fill });
                return;
            }
            fill();
        };

        const applyClassification = (c) => {
            if (!c) {
                setHint('jenis', 'AI tidak dapat menentukan jenis dokumen. Silakan pilih manual.', { warn: true });
                return;
            }
            const pct = (s) => Math.round(s * 100) + '%';
            classEl.hidden = false;
            classEl.innerHTML = '';

            const head = document.createElement('div');
            head.append('Jenis dokumen (IndoBERT): ');
            const strong = document.createElement('span');
            strong.className = 'ai-conf';
            strong.textContent = `${c.label} (${pct(c.confidence)})`;
            head.append(strong);
            classEl.append(head);

            if (c.low_confidence) {
                const warn = document.createElement('div');
                warn.className = 'ai-warn';
                warn.textContent = 'Keyakinan rendah, mohon periksa jenis dokumen.';
                classEl.append(warn);
            }

            const alternatives = (c.top_k || []).filter((t) => t.document_type_id);
            if (alternatives.length > 1) {
                const list = document.createElement('div');
                list.className = 'ai-topk';
                alternatives.forEach((t) => {
                    const btn = document.createElement('button');
                    btn.type = 'button';
                    btn.textContent = `${t.label} · ${pct(t.score)}`;
                    btn.title = 'Pilih jenis ini';
                    btn.addEventListener('click', () => { selectType(t.document_type_id); markAi('jenis', false); });
                    list.append(btn);
                });
                classEl.append(list);
            }

            if (!c.document_type_id) {
                setHint('jenis', `Label "${c.label}" tidak ada di daftar jenis dokumen. Silakan pilih manual.`, { warn: true });
                return;
            }
            const fill = () => { selectType(c.document_type_id); markAi('jenis', true); };
            if (typeInput.value && typeInput.value !== String(c.document_type_id) && !fieldBox('jenis').classList.contains('is-ai-filled')) {
                setHint('jenis', `Saran AI: ${c.label}`, { applyLabel: 'Terapkan saran AI', onApply: fill });
                return;
            }
            fill();
        };

        const analyze = async (file) => {
            const seq = ++requestSeq;
            resetAi();
            panel.hidden = false;

            if (!supported.test(file.name)) {
                setStatus('File ini tidak dibaca AI (hanya PDF/JPG/PNG). Silakan isi formulir manual.', 'error');
                return;
            }
            if (file.size > 10 * 1024 * 1024) {
                setStatus('File melebihi 10 MB, tidak dibaca AI. Silakan isi formulir manual.', 'error');
                return;
            }

            setStatus(`Membaca dokumen "${file.name}"… Anda tetap bisa mengisi formulir.`, 'loading');

            const body = new FormData();
            body.append('file', file);

            try {
                const response = await fetch(endpoint, {
                    method: 'POST',
                    headers: { 'X-CSRF-TOKEN': csrf, 'Accept': 'application/json' },
                    body,
                });
                const data = await response.json().catch(() => ({ ok: false }));
                if (seq !== requestSeq) return; // ada permintaan yang lebih baru

                if (!data.ok) {
                    setStatus(data.message || 'Layanan AI tidak tersedia, silakan isi manual.', 'error');
                    return;
                }

                Object.keys(fieldMap).forEach((name) => applyField(name, data.fields[name] || { status: 'failed' }));
                applyClassification(data.classification);
                setStatus('Formulir diisi otomatis oleh AI. Periksa dan koreksi bila perlu sebelum menyimpan.', 'ok');
            } catch (error) {
                if (seq !== requestSeq) return;
                setStatus('Layanan AI tidak tersedia, silakan isi manual.', 'error');
            }
        };

        // Form dikosongkan hanya saat file DIGANTI. Pemilihan file pertama tidak
        // mengosongkan, supaya isian yang sudah ada (mis. kembalian old() setelah
        // validasi gagal) tetap aman; AI tidak menimpanya, hanya memberi saran.
        let hadFile = false;

        fileInput.addEventListener('change', () => {
            const files = Array.from(fileInput.files || []);
            if (!files.length) {
                panel.hidden = true;
                resetAi();
                return;
            }
            sourceSelect.innerHTML = '';
            files.forEach((file, index) => sourceSelect.add(new Option(file.name, String(index))));
            sourceWrap.hidden = files.length < 2;
            if (hadFile) clearForm();
            hadFile = true;
            analyze(files[0]);
        });

        sourceSelect.addEventListener('change', () => {
            const file = (fileInput.files || [])[Number(sourceSelect.value)];
            if (!file) return;
            clearForm();
            analyze(file);
        });
    })();

    // ===== Preview lampiran + Tanggal Masuk otomatis =====
    // Preview dibuat di browser (object URL), file belum dikirim ke server.
    (() => {
        const fileInput = document.getElementById('attachments');
        const sourceSelect = document.getElementById('aiSource');
        const wrapper = document.getElementById('createDocument');
        const card = document.getElementById('previewCard');
        const tabs = document.getElementById('previewTabs');
        const body = document.getElementById('previewBody');
        const openLink = document.getElementById('previewOpen');
        const receivedAt = document.getElementById('received_at');
        let urls = [];

        const isPdf = (file) => file.type === 'application/pdf' || /\.pdf$/i.test(file.name);
        const isImage = (file) => /^image\/(jpeg|png|gif|webp)$/.test(file.type) || /\.(jpe?g|png|gif|webp)$/i.test(file.name);

        const show = (index) => {
            const file = (fileInput.files || [])[index];
            if (!file) return;
            tabs.querySelectorAll('button').forEach((btn, i) => btn.classList.toggle('is-active', i === index));
            body.innerHTML = '';

            if (isPdf(file) || isImage(file)) {
                const el = document.createElement(isPdf(file) ? 'iframe' : 'img');
                el.src = urls[index];
                el.title = file.name;
                if (el.tagName === 'IMG') el.alt = file.name;
                body.append(el);
                openLink.href = urls[index];
                openLink.hidden = false;
            } else {
                const empty = document.createElement('div');
                empty.className = 'preview-empty';
                empty.textContent = `Preview tidak tersedia untuk "${file.name}". Hanya PDF dan gambar yang bisa ditampilkan.`;
                body.append(empty);
                openLink.hidden = true;
            }
        };

        // Isi waktu sekarang (format input datetime-local: YYYY-MM-DDTHH:MM, waktu lokal).
        // File pertama: isi hanya jika kosong. File diganti: selalu diisi ulang.
        let hadFile = false;
        const fillReceivedAt = () => {
            const replacing = hadFile;
            hadFile = true;
            if (!replacing && receivedAt.value) return;
            const now = new Date();
            const pad = (n) => String(n).padStart(2, '0');
            receivedAt.value = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}`;
        };

        fileInput.addEventListener('change', () => {
            urls.forEach((url) => URL.revokeObjectURL(url));
            const files = Array.from(fileInput.files || []);
            urls = files.map((file) => URL.createObjectURL(file));

            tabs.innerHTML = '';
            if (!files.length) {
                card.hidden = true;
                wrapper.classList.remove('has-preview');
                return;
            }

            files.forEach((file, index) => {
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.textContent = file.name;
                btn.title = file.name;
                btn.addEventListener('click', () => show(index));
                tabs.append(btn);
            });
            tabs.hidden = files.length < 2;
            card.hidden = false;
            wrapper.classList.add('has-preview');
            show(0);
            fillReceivedAt();
        });

        // Ganti "Dokumen utama untuk dibaca AI" → preview ikut pindah.
        sourceSelect.addEventListener('change', () => show(Number(sourceSelect.value)));
    })();
</script>
@endpush
