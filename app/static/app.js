  const CATEGORIES = ['pattern', 'verbal', 'logic', 'numerical'];
  const CATEGORY_LABELS = { pattern: 'Pattern', verbal: 'Verbal', logic: 'Logic', numerical: 'Numerical' };
  const TOTAL_QUESTIONS = 12;

  const introScreen = document.getElementById('introScreen');
  const quizScreen = document.getElementById('quizScreen');
  const resultsScreen = document.getElementById('resultsScreen');
  const startBtn = document.getElementById('startBtn');
  const questionArea = document.getElementById('questionArea');
  const progressText = document.getElementById('progressText');
  const progressFill = document.getElementById('progressFill');
  const categoryTag = document.getElementById('categoryTag');
  const difficultyTag = document.getElementById('difficultyTag');
  const retryBtn = document.getElementById('retryBtn');

  let state = {
    questionIndex: 0,
    difficulty: 'medium',
    streak: 0,
    answers: [], // {category, correct}
  };

  function nextCategory() {
    return CATEGORIES[state.questionIndex % CATEGORIES.length];
  }

  function adjustDifficulty(wasCorrect) {
    state.streak = wasCorrect ? state.streak + 1 : Math.min(state.streak - 1, 0) - 1;
    if (state.streak >= 2) {
      state.difficulty = state.difficulty === 'easy' ? 'medium' : state.difficulty === 'medium' ? 'hard' : 'hard';
      state.streak = 0;
    } else if (state.streak <= -2) {
      state.difficulty = state.difficulty === 'hard' ? 'medium' : state.difficulty === 'medium' ? 'easy' : 'easy';
      state.streak = 0;
    }
  }

  async function loadQuestion() {
    questionArea.innerHTML = '<div class="loading-state">Writing your next puzzle…</div>';
    const category = nextCategory();

    categoryTag.textContent = CATEGORY_LABELS[category];
    difficultyTag.textContent = state.difficulty;
    progressText.textContent = `${state.questionIndex + 1} / ${TOTAL_QUESTIONS}`;
    progressFill.style.width = `${(state.questionIndex / TOTAL_QUESTIONS) * 100}%`;

    try {
      const res = await fetch('/api/question', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ category, difficulty: state.difficulty }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Request failed (${res.status})`);
      }
      const question = await res.json();
      renderQuestion(question);
    } catch (err) {
      questionArea.innerHTML = `<div class="error-box">${err.message || 'Something went wrong loading the next question.'}</div>`;
    }
  }

  function renderQuestion(question) {
    questionArea.innerHTML = `
      <div class="question-text">${question.prompt}</div>
      <div class="options">
        ${question.options.map((opt, i) => `<button class="option" data-idx="${i}">${opt}</button>`).join('')}
      </div>
      <div id="feedbackArea"></div>
    `;

    questionArea.querySelectorAll('.option').forEach(btn => {
      btn.addEventListener('click', () => submitAnswer(question.question_id, parseInt(btn.dataset.idx), question.category));
    });
  }

  async function submitAnswer(questionId, selectedIndex, category) {
    const optionBtns = questionArea.querySelectorAll('.option');
    optionBtns.forEach(b => b.disabled = true);

    try {
      const res = await fetch('/api/answer', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question_id: questionId, selected_index: selectedIndex }),
      });
      if (!res.ok) throw new Error('Could not check your answer.');
      const result = await res.json();

      optionBtns[selectedIndex].classList.add(result.correct ? 'selected-correct' : 'selected-wrong');
      if (!result.correct) optionBtns[result.correct_index].classList.add('reveal-correct');

      const feedbackArea = document.getElementById('feedbackArea');
      feedbackArea.innerHTML = `
        <div class="feedback ${result.correct ? 'correct' : 'incorrect'}">${result.explanation}</div>
        <button class="primary next-btn" id="nextBtn">${state.questionIndex + 1 >= TOTAL_QUESTIONS ? 'See Results' : 'Next'}</button>
      `;

      state.answers.push({ category, correct: result.correct });
      adjustDifficulty(result.correct);

      document.getElementById('nextBtn').addEventListener('click', () => {
        state.questionIndex += 1;
        if (state.questionIndex >= TOTAL_QUESTIONS) {
          showResults();
        } else {
          loadQuestion();
        }
      });
    } catch (err) {
      questionArea.innerHTML += `<div class="error-box">${err.message}</div>`;
    }
  }

  function showResults() {
    quizScreen.classList.add('hidden');
    resultsScreen.classList.remove('hidden');

    const totalCorrect = state.answers.filter(a => a.correct).length;
    const score = Math.round((totalCorrect / TOTAL_QUESTIONS) * 100);
    document.getElementById('scoreNumber').textContent = score;

    const breakdown = document.getElementById('categoryBreakdown');
    const categoryBreakdownForApi = {};
    breakdown.innerHTML = CATEGORIES.map(cat => {
      const catAnswers = state.answers.filter(a => a.category === cat);
      const correct = catAnswers.filter(a => a.correct).length;
      const total = catAnswers.length || 1;
      const pct = (correct / total) * 100;
      categoryBreakdownForApi[cat] = { correct, total };
      return `
        <div class="breakdown-row">
          <span class="breakdown-label">${CATEGORY_LABELS[cat]}</span>
          <div class="breakdown-track"><div class="breakdown-fill" style="width:${pct}%"></div></div>
          <span class="breakdown-fraction">${correct}/${total}</span>
        </div>
      `;
    }).join('');

    if (typeof submitQuizCompletion === 'function') {
      submitQuizCompletion(score, categoryBreakdownForApi);
    }

    const growthNote = document.getElementById('growthNote');
    if (score >= 75) {
      growthNote.textContent = "Strong run across the board. If a category felt easy, try it again on a harder difficulty next time.";
    } else if (score >= 45) {
      growthNote.textContent = "A solid mix of hits and misses — completely normal, these puzzles are designed to get harder as you go. Worth another round on whichever category felt trickiest.";
    } else {
      growthNote.textContent = "Reasoning puzzles like these are a skill that improves with practice, not a fixed measure of anything. Try again — the questions are freshly generated every time.";
    }
  }

  startBtn.addEventListener('click', () => {
    introScreen.classList.add('hidden');
    quizScreen.classList.remove('hidden');
    loadQuestion();
  });

  retryBtn.addEventListener('click', () => {
    state = { questionIndex: 0, difficulty: 'medium', streak: 0, answers: [] };
    resultsScreen.classList.add('hidden');
    introScreen.classList.remove('hidden');
  });

  // ---------- Mode switching ----------
  const tabQuiz = document.getElementById('tabQuiz');
  const tabInsights = document.getElementById('tabInsights');
  const quizMode = document.getElementById('quizMode');
  const insightsMode = document.getElementById('insightsMode');

  tabQuiz.addEventListener('click', () => {
    tabQuiz.classList.add('active');
    tabInsights.classList.remove('active');
    quizMode.classList.remove('hidden');
    insightsMode.classList.add('hidden');
  });

  tabInsights.addEventListener('click', () => {
    tabInsights.classList.add('active');
    tabQuiz.classList.remove('active');
    insightsMode.classList.remove('hidden');
    quizMode.classList.add('hidden');
  });

  // ---------- Conversation Insights ----------
  const chatInput = document.getElementById('chatInput');
  const insightsCharCount = document.getElementById('insightsCharCount');
  const analyzeBtn = document.getElementById('analyzeBtn');
  const insightsErrorZone = document.getElementById('insightsErrorZone');
  const insightsInputScreen = document.getElementById('insightsInputScreen');
  const insightsResultsScreen = document.getElementById('insightsResultsScreen');

  const INSIGHTS_MAX_CHARS = 8000;
  const INSIGHTS_MIN_CHARS = 300;

  chatInput.addEventListener('input', () => {
    const len = chatInput.value.length;
    insightsCharCount.textContent = `${len} / ${INSIGHTS_MAX_CHARS}`;
    insightsCharCount.classList.toggle('warn', len > INSIGHTS_MAX_CHARS);
  });

  analyzeBtn.addEventListener('click', async () => {
    const text = chatInput.value.trim();
    insightsErrorZone.innerHTML = '';

    if (text.length < INSIGHTS_MIN_CHARS) {
      insightsErrorZone.innerHTML = `<div class="error-box">Paste at least ${INSIGHTS_MIN_CHARS} characters — too little conversation to reflect on meaningfully.</div>`;
      return;
    }

    analyzeBtn.disabled = true;
    analyzeBtn.textContent = 'Reading through it…';

    try {
      const res = await fetch('/api/insights', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ chat_text: text }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Request failed (${res.status})`);
      }
      const data = await res.json();
      renderInsights(data);
    } catch (err) {
      insightsErrorZone.innerHTML = `<div class="error-box">${err.message || 'Something went wrong analyzing this chat.'}</div>`;
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtn.textContent = 'Analyze';
    }
  });

  function renderInsights(data) {
    document.getElementById('archetypeLabel').textContent = data.archetype;
    document.getElementById('archetypeBlurb').textContent = data.archetype_blurb;

    const traitsZone = document.getElementById('traitsZone');
    traitsZone.innerHTML = data.traits.map(t => `
      <div class="trait-card">
        <div class="trait-name">${t.name}</div>
        <div class="trait-description">${t.description}</div>
      </div>
    `).join('');

    document.getElementById('notableMoment').textContent = data.notable_moment;

    insightsInputScreen.classList.add('hidden');
    insightsResultsScreen.classList.remove('hidden');
  }

  document.getElementById('insightsRetryBtn').addEventListener('click', () => {
    chatInput.value = '';
    insightsCharCount.textContent = `0 / ${INSIGHTS_MAX_CHARS}`;
    insightsResultsScreen.classList.add('hidden');
    insightsInputScreen.classList.remove('hidden');
  });
