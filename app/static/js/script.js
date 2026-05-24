const errorsMock = [
    { id: 1, error_message: `(:0497 ВЦ МОСК 109609101 25 02 18 15:\nЮ1 0009 201 42617221+096+14273633\nЮ2 *O006 ДАТА И ВРЕМЯ :)`, short_description: "Время операции меньше или равно времени последней операции", error_code: "*O006", object_type: "поезд", object_index: "42617221+096+14273633", message_type: "201", original_message: `(:201 2105 42617221 096 14273633 25 02 17 40 01/02:\n240 00002771 1 18 00 8807 12345 ИВАНОВ:)` },
    { id: 2, error_message: `(:0497 ВЦ МОСК 109609101 26 03 15 35:\nЮ1 0009 200 25268901+128+21092637\nЮ2 *O215 НАРУШЕНА ПОСЛЕДОВАТЕЛЬНОСТЬ :)`, short_description: "Нарушена последовательность операций", error_code: "*O215", object_type: "поезд", object_index: "25268901+128+21092637", message_type: "200", original_message: `(:200 3201 25268901 128 21092637 26 03 15 35 02/03:\n240 00002771 1 15 00 8810 54321 ПЕТРОВ:)` },
    { id: 3, error_message: `(:0497 ВЦ МОСК 109609101 06 03 10 55:\nЮ1 0009 2402 52739122+055+41326172\nЮ2 *O464 УТОЧНИТЕ ПОРЯДКОВЫЙ НОМЕР СОСТАВА :)`, short_description: "Уточните порядковый номер состава", error_code: "*O464", object_type: "поезд", object_index: "52739122+055+41326172", message_type: "208", original_message: `(:208 5273 52739122 055 41326172 06 03 10 55 01/02:\n240 00002771 1 10 30 8807 11111 СМИРНОВ:)` },
    { id: 4, error_message: `(:0497 ВЦ МОСК 109609101 17 02 13 30:\nЮ1 0009 200 21345216+013+24189010\nЮ2 *O298 НЕВЕРНЫЙ ВИД СЛЕДОВАНИЯ :)`, short_description: "Неверный вид следования для номера поезда", error_code: "*O298", object_type: "поезд", object_index: "21345216+013+24189010", message_type: "200", original_message: `(:200 6500 21345216 013 24189010 17 02 13 30 01/02:\n240 00002771 6 18 00 8807 12345 ИВАНОВ:)` },
    { id: 5, error_message: `(:0497 ВЦ МОСК 109609101 19 04 16 30:\nЮ1 0009 200 80015243+113+92061731\nЮ2 *O281 ЛОКОМОТИВ С ПОЕЗДОМ :)`, short_description: "Локомотив уже прицеплен к другому поезду", error_code: "*O281", object_type: "поезд", object_index: "80015243+113+92061731", message_type: "200", original_message: `(:200 1532 80015243 113 92061731 19 04 16 30 01/02 0:\n240 00001378 1 16 00 7123 36400 СЕМЕНОВ:)` },
    { id: 6, error_message: `(:0497 ВЦ МОСК 109609101 19 04 12 30:\nЮ1 0009 333 54113398+009+11825172\nЮ2 *O233 НЕ ПОСЛ. ОПЕРАЦИЯ :)`, short_description: "Отменяемая операция не является последней", error_code: "*O233", object_type: "поезд", object_index: "54113398+009+11825172", message_type: "333", original_message: `(:333 200 1532 54113398+009+11825172)` },
    { id: 7, error_message: `(:0497 ВЦ МОСК 109609101 18 04 17 35:\nЮ1 0009 201 58922220+019+21738153\nЮ2 *O565 НЕСООТВЕТСТВИЕ ЛОКОМОТИВА :)`, short_description: "Локомотив при прибытии не соответствует локомотиву отправления", error_code: "*O565", object_type: "поезд", object_index: "58922220+019+21738153", message_type: "201", original_message: `(:201 1908 58922220 019 21738153 18 04 17 35 02/03 1:\n240 00006275 1 17 35 9302 82001 ФРОЛОВ:)` }
];

function getOperationName(messageType) {
    const map = {
        '200': 'Отправление',
        '201': 'Прибытие',
        '205': 'Готовность к отправлению',
        '202': 'Проследование',
        '203': 'Расформирование',
        '208': 'Формирование',
        '333': 'Отмена'
    };
    return map[messageType] || `Сообщение ${messageType}`;
}

function formatObjectDisplay(objType, objIndex) {
    const type = (objType && objType.trim()) ? objType : "объект";
    return `${type} ${objIndex}`;
}

function renderErrorsTable() {
    const tbody = document.getElementById('errors-table-body');
    tbody.innerHTML = '';
    errorsMock.forEach((error, idx) => {
        const row = tbody.insertRow();
        row.insertCell(0).textContent = idx + 1;
        row.insertCell(1).textContent = formatObjectDisplay(error.object_type, error.object_index);
        row.insertCell(2).textContent = getOperationName(error.message_type);
        
        const statusCell = row.insertCell(3);
        statusCell.innerHTML = '<span class="status-rejected">Отклонено</span>';
   
        const actionsCell = row.insertCell(4);
        
        const btnOriginal = document.createElement('button');
        btnOriginal.textContent = 'Исходное сообщение';
        btnOriginal.className = 'btn';
        btnOriginal.onclick = (e) => {
            e.stopPropagation();
            showOriginalMessage(error.original_message);
        };
        
        const btnCode = document.createElement('button');
        btnCode.textContent = 'Код ошибки';
        btnCode.className = 'btn';
        btnCode.onclick = (e) => {
            e.stopPropagation();
            showErrorMessage(error.error_message);
        };
        
        const btnDetail = document.createElement('button');
        btnDetail.textContent = 'Подробнее';
        btnDetail.className = 'btn';
        btnDetail.onclick = (e) => {
            e.stopPropagation();
            showDetailModal(error);
        };
        
        actionsCell.appendChild(btnOriginal);
        actionsCell.appendChild(btnCode);
        actionsCell.appendChild(btnDetail);
    });
}

function attachModalCloseHandler() {
    const closeBtn = document.querySelector('.modal .close');
    if (closeBtn) {
        closeBtn.onclick = closeModal;
    }
}

function showOriginalMessage(originalMessage) {
    const modalBody = document.getElementById('modal-body');
    modalBody.innerHTML = `
        <div class="modal-body-section">
            <h3>Исходное сообщение</h3>
            <pre>${escapeHtml(originalMessage)}</pre>
        </div>
        <div class="modal-actions">
            <button class="btn btn-secondary" id="modal-close-btn">Закрыть</button>
        </div>
    `;
    document.getElementById('modal').style.display = 'flex';
    document.getElementById('modal-close-btn').onclick = closeModal;
    attachModalCloseHandler(); 
}

function showErrorMessage(errorMessage) {
    const modalBody = document.getElementById('modal-body');
    modalBody.innerHTML = `
        <div class="modal-body-section">
            <h3>Код ошибки</h3>
            <pre>${escapeHtml(errorMessage)}</pre>
        </div>
        <div class="modal-actions">
            <button class="btn btn-secondary" id="modal-close-btn">Закрыть</button>
        </div>
    `;
    document.getElementById('modal').style.display = 'flex';
    document.getElementById('modal-close-btn').onclick = closeModal;
    attachModalCloseHandler();
}

function showDetailModal(error) {
    const modalBody = document.getElementById('modal-body');
    modalBody.innerHTML = `
        <div class="modal-body-section">
            <h3>Краткое описание</h3>
            <p>${escapeHtml(error.short_description)}</p>
            <p><strong>Объект:</strong> ${escapeHtml(formatObjectDisplay(error.object_type, error.object_index))}</p>
            <p><strong>Операция:</strong> ${getOperationName(error.message_type)}</p>
        </div>
        <div class="modal-actions">
            <button class="btn btn-secondary" id="modal-cancel-btn">Отмена</button>
            <button class="btn btn-analyze" id="modal-analyze-btn">Анализировать</button>
        </div>
    `;
    document.getElementById('modal').style.display = 'flex';
    document.getElementById('modal-cancel-btn').onclick = closeModal;
    attachModalCloseHandler();
    
    document.getElementById('modal-analyze-btn').onclick = () => {
        setModalLoading(true);
        analyzeError(error.error_message, error.original_message).then(resultText => {
            showAnalysisResult(resultText);
        }).catch(err => {
            showAnalysisResult(`Ошибка анализа: ${err.message}`);
        });
    };
}

function showAnalysisResult(resultText) {
    const modalBody = document.getElementById('modal-body');
    modalBody.innerHTML = `
        <div class="modal-body-section">
            <h3>Результат анализа</h3>
            <div style="background:#eef3f8; padding:1rem; border-radius:14px; border: 1px solid #d8e4f0; white-space:pre-wrap;">${escapeHtml(resultText)}</div>
        </div>
        <div class="modal-actions">
            <button class="btn btn-secondary" id="modal-close-result">Закрыть</button>
        </div>
    `;
    document.getElementById('modal-close-result').onclick = closeModal;
    attachModalCloseHandler();
}

function setModalLoading(isLoading) {
    const modalBody = document.getElementById('modal-body');
    if (isLoading) {
        modalBody.innerHTML = `<div style="text-align:center; padding:2rem;">Анализируем ошибку...</div>`;
        attachModalCloseHandler(); 
    }
}

async function analyzeError(errorMessage, originalMessage) {
    const response = await fetch('/api/v1/errors/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
            error_message: errorMessage,
            original_message: originalMessage
        })
    });
    if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Ошибка сервера');
    }
    const data = await response.json();
    return data.generated_text;
}

function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/[&<>]/g, function(m) {
        if (m === '&') return '&amp;';
        if (m === '<') return '&lt;';
        if (m === '>') return '&gt;';
        return m;
    });
}

function closeModal() {
    document.getElementById('modal').style.display = 'none';
}

window.onclick = function(event) {
    const modal = document.getElementById('modal');
    if (event.target === modal) closeModal();
};

renderErrorsTable();