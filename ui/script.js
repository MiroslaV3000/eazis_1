// script.js

// Указываем полный адрес вашего FastAPI-сервера
const API_BASE_URL = 'http://localhost:8000';

document.addEventListener('DOMContentLoaded', () => {
    const searchForm = document.getElementById('search-form');
    const calculateBtn = document.getElementById('calculate-btn');
    const resultsContainer = document.getElementById('results-container');
    const searchSection = document.getElementById('search-section');
    const calculateSection = document.getElementById('calculate-section');
    const evaluationReport = document.getElementById('evaluation-report');
    const backToSearchBtn = document.getElementById('back-to-search-btn'); // Новая кнопка

    /**
     * Функция для переключения между секциями.
     * @param {boolean} showSearch - Если true, показать поиск; иначе, показать отчёт.
     */
    function toggleSection(showSearch) {
        if (showSearch) {
            searchSection.classList.remove('hidden');
            calculateSection.classList.add('hidden');
        } else {
            searchSection.classList.add('hidden');
            calculateSection.classList.remove('hidden');
        }
    }

    // Обработчик кнопки "Оценить Качество Поиска"
    calculateBtn.addEventListener('click', () => {
        toggleSection(false);
        fetchEvaluationData();
    });

    // Обработчик кнопки "Обратно к Поиску"
    backToSearchBtn.addEventListener('click', () => {
        toggleSection(true); // Показываем секцию поиска
    });

    // Обработчик формы поиска
    searchForm.addEventListener('submit', (e) => {
        e.preventDefault();
        toggleSection(true);
        const query = document.getElementById('query-input').value.trim();
        const limit = document.getElementById('limit-input').value;
        const threshold = document.getElementById('threshold-input').value;

        if (query) {
            fetchSearchResults(query, limit, threshold);
        }
    });

    /**
     * Запрос к API для поиска
     */
    async function fetchSearchResults(query, limit, threshold) {
        resultsContainer.innerHTML = '<h2>Загрузка результатов...</h2>';

        // Формируем полный URL с использованием API_BASE_URL
        const url = `${API_BASE_URL}/api/search?query=${encodeURIComponent(query)}&limit=${limit}&score_threshold=${threshold}`;

        try {
            const response = await fetch(url);
            const data = await response.json();

            if (response.ok && data.status === 'success') {
                renderSearchResults(data);
            } else {
                resultsContainer.innerHTML = `<h2 class="error">Ошибка поиска: ${data.detail || 'Неизвестная ошибка'}</h2>`;
            }
        } catch (error) {
            resultsContainer.innerHTML = `<h2 class="error">Произошла ошибка при получении данных: ${error.message}</h2>`;
            console.error('Ошибка fetchSearchResults:', error);
        }
    }

    /**
     * Отображение результатов поиска
     */
    function renderSearchResults(data) {
        resultsContainer.innerHTML = '';
        if (data.total_found === 0) {
            resultsContainer.innerHTML = `<h3>По запросу "${data.query}" ничего не найдено.</h3>`;
            return;
        }

        const headerHtml = `
            <h3>Найдено ${data.total_found} документов по запросу: "${data.query}"</h3>
        `;
        resultsContainer.insertAdjacentHTML('beforeend', headerHtml);

        data.results.forEach(item => {
            const matchingWordsHtml = (item.matching_words || []).map(word =>
                `<span class="match-tag">${word}</span>`
            ).join('');

            const resultHtml = `
                <div class="result-item">
                    <h3><a href="${item.url}" target="_blank" rel="noopener noreferrer">${item.title}</a></h3>
                    <p class="snippet">${item.snippet}</p>
                    <div class="meta-info">
                        Ранг: <strong>${item.rank.toFixed(4)}</strong> | Дата: ${item.date} | ID: ${item.document_id}
                    </div>
                    <div class="match-list">
                        <strong>Слова запроса в документе (${item.matching_words_count || 0}):</strong>
                        ${matchingWordsHtml || '<em>Слов не найдено.</em>'}
                    </div>
                </div>
            `;
            resultsContainer.insertAdjacentHTML('beforeend', resultHtml);
        });
    }

    /**
     * Запрос к API для оценки качества
     */
    async function fetchEvaluationData() {
        evaluationReport.innerHTML = '<h2>Загрузка отчёта по оценке качества...</h2>';

        // Формируем полный URL с использованием API_BASE_URL
        const url = `${API_BASE_URL}/api/calculate`;

        try {
            const response = await fetch(url);
            const data = await response.json();

            if (response.ok) {
                renderEvaluationReport(data);
            } else {
                evaluationReport.innerHTML = `<h2 class="error">Ошибка оценки: ${data.detail || 'Неизвестная ошибка'}</h2>`;
            }
        } catch (error) {
            evaluationReport.innerHTML = `<h2 class="error">Произошла ошибка при получении отчёта: ${error.message}</h2>`;
            console.error('Ошибка fetchEvaluationData:', error);
        }
    }

    /**
     * Отображение отчёта по оценке качества (таблицы и графики)
     */
    function renderEvaluationReport(data) {
        evaluationReport.innerHTML = '';

        // 1. Таблица детальных результатов
        evaluationReport.insertAdjacentHTML('beforeend', '<h3>Детальные результаты по запросам</h3>');
        const detailedTableHtml = buildDetailedTable(data.detailed_results);
        evaluationReport.insertAdjacentHTML('beforeend', detailedTableHtml);

        // 2. Таблицы Micro и Macro Average
        evaluationReport.insertAdjacentHTML('beforeend', '<h3>Сводные метрики</h3>');
        const microMacroHtml = buildSummaryTable('Micro Average', data.micro_average) +
                               buildSummaryTable('Macro Average', data.macro_average);
        evaluationReport.insertAdjacentHTML('beforeend', microMacroHtml);

        // 3. Секция графиков
        evaluationReport.insertAdjacentHTML('beforeend', '<div class="charts-grid" id="charts-grid"></div>');
        const chartsGrid = document.getElementById('charts-grid');

        // График метрик по запросам
        chartsGrid.insertAdjacentHTML('beforeend', '<div class="chart-container"><canvas id="queryMetricsChart"></canvas></div>');
        renderQueryMetricsChart(data.detailed_results);

        // График сводных метрик
        chartsGrid.insertAdjacentHTML('beforeend', '<div class="chart-container"><canvas id="summaryMetricsChart"></canvas></div>');
        renderSummaryMetricsChart(data.micro_average, data.macro_average);
    }

    /**
     * Создание HTML для детальной таблицы
     */
    function buildDetailedTable(results) {
        let html = `
            <table>
                <thead>
                    <tr>
                        <th>Запрос</th>
                        <th>Ground Truth (C+A)</th>
                        <th>Найдено (A+B)</th>
                        <th>TP (A)</th>
                        <th>FP (B)</th>
                        <th>FN (C)</th>
                        <th>Recall</th>
                        <th>Precision</th>
                        <th>F1</th>
                    </tr>
                </thead>
                <tbody>
        `;

        results.forEach(item => {
            html += `
                <tr>
                    <td>${item.query}</td>
                    <td>${item.ground_truth_total}</td>
                    <td>${item.found_total}</td>
                    <td>${item.TP_FoundRelevant_a}</td>
                    <td>${item.FP_FoundIrrelevant_b}</td>
                    <td>${item.FN_NotFoundRelevant_c}</td>
                    <td>${item.Recall.toFixed(4)}</td>
                    <td>${item.Precision.toFixed(4)}</td>
                    <td>${item.F1_Measure.toFixed(4)}</td>
                </tr>
            `;
        });

        html += '</tbody></table>';
        return html;
    }

    /**
     * Создание HTML для сводных таблиц (Micro/Macro)
     */
    function buildSummaryTable(title, data) {
        const prefix = title.split(' ')[0]; // Micro или Macro
        return `
            <h4>${title}</h4>
            <table>
                <thead>
                    <tr>
                        <th>${prefix} Recall</th>
                        <th>${prefix} Precision</th>
                        <th>${prefix} F1-Measure</th>
                        ${title === 'Micro Average' ? '<th>Micro TP</th><th>Micro FP</th><th>Micro FN</th>' : ''}
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>${(data[`${prefix}_Recall`] || 0).toFixed(4)}</td>
                        <td>${(data[`${prefix}_Precision`] || 0).toFixed(4)}</td>
                        <td>${(data[`${prefix}_F1_Measure`] || 0).toFixed(4)}</td>
                        ${title === 'Micro Average' ? `<td>${data.Micro_TP_FoundRelevant_a}</td><td>${data.Micro_FP_FoundIrrelevant_b}</td><td>${data.Micro_FN_NotFoundRelevant_c}</td>` : ''}
                    </tr>
                </tbody>
            </table>
        `;
    }

    /**
     * График метрик Recall, Precision, F1 по запросам
     */
    function renderQueryMetricsChart(results) {
        // Уничтожаем предыдущий график, если он есть
        const existingChart = Chart.getChart('queryMetricsChart');
        if (existingChart) existingChart.destroy();

        const ctx = document.getElementById('queryMetricsChart').getContext('2d');
        const labels = results.map(item => item.query);
        const recallData = results.map(item => item.Recall);
        const precisionData = results.map(item => item.Precision);
        const f1Data = results.map(item => item.F1_Measure);

        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Recall (Полнота)',
                        data: recallData,
                        backgroundColor: 'rgba(0, 123, 255, 0.6)',
                        borderColor: 'rgba(0, 123, 255, 1)',
                        borderWidth: 1
                    },
                    {
                        label: 'Precision (Точность)',
                        data: precisionData,
                        backgroundColor: 'rgba(40, 167, 69, 0.6)',
                        borderColor: 'rgba(40, 167, 69, 1)',
                        borderWidth: 1
                    },
                    {
                        label: 'F1-Measure',
                        data: f1Data,
                        backgroundColor: 'rgba(255, 193, 7, 0.6)',
                        borderColor: 'rgba(255, 193, 7, 1)',
                        borderWidth: 1
                    }
                ]
            },
            options: {
                responsive: true,
                plugins: {
                    title: {
                        display: true,
                        text: 'Метрики качества (Recall, Precision, F1) по каждому запросу'
                    },
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 1.05,
                        title: {
                            display: true,
                            text: 'Значение Метрики'
                        }
                    },
                    x: {
                        title: {
                            display: true,
                            text: 'Поисковые Запросы'
                        }
                    }
                }
            }
        });
    }

    /**
     * График сводных метрик (Micro и Macro)
     */
    function renderSummaryMetricsChart(micro, macro) {
        // Уничтожаем предыдущий график, если он есть
        const existingChart = Chart.getChart('summaryMetricsChart');
        if (existingChart) existingChart.destroy();

        const ctx = document.getElementById('summaryMetricsChart').getContext('2d');
        const labels = ['Recall (Полнота)', 'Precision (Точность)', 'F1-Measure'];

        new Chart(ctx, {
            type: 'polarArea',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Micro Average',
                        data: [micro.Micro_Recall, micro.Micro_Precision, micro.Micro_F1_Measure],
                        backgroundColor: [
                            'rgba(255, 99, 132, 0.5)',
                            'rgba(54, 162, 235, 0.5)',
                            'rgba(255, 206, 86, 0.5)'
                        ],
                        borderColor: [
                            'rgba(255, 99, 132, 1)',
                            'rgba(54, 162, 235, 1)',
                            'rgba(255, 206, 86, 1)'
                        ],
                        borderWidth: 1
                    },
                    {
                        label: 'Macro Average',
                        data: [macro.Macro_Recall, macro.Macro_Precision, macro.Macro_F1_Measure],
                        backgroundColor: [
                            'rgba(75, 192, 192, 0.5)',
                            'rgba(153, 102, 255, 0.5)',
                            'rgba(255, 159, 64, 0.5)'
                        ],
                        borderColor: [
                            'rgba(75, 192, 192, 1)',
                            'rgba(153, 102, 255, 1)',
                            'rgba(255, 159, 64, 1)'
                        ],
                        borderWidth: 1
                    }
                ]
            },
            options: {
                responsive: true,
                plugins: {
                    title: {
                        display: true,
                        text: 'Сводные метрики: Micro и Macro Average'
                    }
                },
                scales: {
                    r: {
                        suggestedMin: 0,
                        suggestedMax: 1
                    }
                }
            }
        });
    }

    // Инициализация: показать секцию поиска при загрузке
    toggleSection(true);
});