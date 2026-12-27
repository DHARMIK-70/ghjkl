/** Learning Zone (/learn, /learn/:topic) & Financial Dictionary view. */

import { escapeHtml, t } from "./formatters.js";

export async function renderLearnView(container, ctx, routeInfo) {
  const { apiBase, apiFetch, language, navigate, notify, openChat, dict, signal } = ctx;
  const topicFilter = routeInfo.param || "";
  let activeTab = routeInfo.query.get("tab") === "dictionary" ? "dictionary" : "courses";
  let selectedLevel = "";
  let selectedCategory = "";
  let searchQuery = "";

  let dictQuery = routeInfo.query.get("term") || "";
  let dictLetter = "";
  let selectedTermDetail = null;

  let activeCourse = null;
  let activeLesson = null;
  let showExerciseAnswer = false;
  let coursesData = { categories: [], courses: [] };
  let dictionaryTerms = [];
  let bookmarks = [];
  let dailyFact = null;

  const loadInitial = async () => {
    container.innerHTML = `<div class="sm-learn-skeleton"></div>`;
    try {
      const params = new URLSearchParams({ language });
      if (topicFilter) params.set("topic_id", topicFilter);
      if (selectedLevel) params.set("level", selectedLevel);
      if (selectedCategory) params.set("category", selectedCategory);
      if (searchQuery) params.set("search", searchQuery);

      const [cRes, dRes] = await Promise.all([
        apiFetch(`${apiBase.learning}/courses?${params.toString()}`, { signal }),
        apiFetch(`${apiBase.learning}/dashboard?language=${language}`, { signal }),
      ]);
      coursesData = cRes.data || { categories: [], courses: [] };
      dailyFact = dRes.data?.daily_fact || null;

      if (coursesData.courses.length === 1 && topicFilter && !activeCourse && !activeLesson) {
        await openCourse(coursesData.courses[0].slug);
        return;
      }
      if (activeTab === "dictionary") {
        await loadDictionary();
      }
    } catch (err) {
      container.innerHTML = `<div class="sm-learn-banner sm-learn-banner-error">${escapeHtml(err.message || t(dict, "common.error_title"))}</div>`;
      return;
    }
    render();
  };

  const openCourse = async (slugOrId) => {
    const res = await apiFetch(`${apiBase.learning}/courses/${slugOrId}?language=${language}`, { signal });
    activeCourse = res.data;
    activeLesson = null;
    render();
  };

  const openLesson = async (slugOrId) => {
    const res = await apiFetch(`${apiBase.learning}/lessons/${slugOrId}?language=${language}`, { signal });
    activeLesson = res.data;
    showExerciseAnswer = false;
    render();
  };

  const loadDictionary = async () => {
    const params = new URLSearchParams({ language });
    if (dictQuery) params.set("q", dictQuery);
    if (dictLetter) params.set("letter", dictLetter);
    const res = await apiFetch(`${apiBase.learning}/glossary?${params.toString()}`, { signal });
    dictionaryTerms = res.data?.terms || [];
    if (dictQuery && dictionaryTerms.length === 1) {
      selectedTermDetail = dictionaryTerms[0];
    }
  };

  const loadBookmarks = async () => {
    try {
      const res = await apiFetch(`${apiBase.learning}/bookmarks?language=${language}`, { signal });
      bookmarks = res.data?.bookmarks || [];
    } catch (err) {
      bookmarks = [];
      notify(err.message || "Sign in to view saved lessons.", "info");
    }
  };

  const render = () => {
    container.innerHTML = `
      <div class="sm-learn-header">
        <div>
          <h1 class="sm-learn-title">${escapeHtml(t(dict, "learn.title"))}</h1>
          <p class="sm-learn-subtitle">${escapeHtml(t(dict, "learn.subtitle"))}</p>
        </div>
        ${
          topicFilter
            ? `<button class="sm-learn-btn sm-learn-btn-secondary sm-learn-btn-sm" id="sm-learn-clear-topic">All 15 Categories (Current: ${escapeHtml(topicFilter)})</button>`
            : `<span class="sm-learn-badge sm-learn-badge-lime">15 Categories · 30 Lessons · 100+ Terms</span>`
        }
      </div>

      ${
        dailyFact
          ? `<div class="sm-learn-banner"><strong>Daily Financial Fact (${escapeHtml(dailyFact.topic_id)}):</strong> ${escapeHtml(dailyFact.fact)}</div>`
          : ""
      }

      <div class="sm-learn-subnav">
        <button class="sm-learn-tab ${activeTab === "courses" ? "is-active" : ""}" data-ltab="courses">${escapeHtml(t(dict, "learn.courses_tab"))}</button>
        <button class="sm-learn-tab ${activeTab === "dictionary" ? "is-active" : ""}" data-ltab="dictionary">${escapeHtml(t(dict, "learn.dictionary_tab"))}</button>
        <button class="sm-learn-tab ${activeTab === "bookmarks" ? "is-active" : ""}" data-ltab="bookmarks">${escapeHtml(t(dict, "learn.bookmarks_tab"))}</button>
      </div>

      <div id="sm-learn-body">
        ${
          activeTab === "dictionary"
            ? renderDictionaryBody()
            : activeTab === "bookmarks"
            ? renderBookmarksBody()
            : activeLesson
            ? renderLessonReader()
            : activeCourse
            ? renderCourseOutline()
            : renderCoursesCatalog()
        }
      </div>
    `;

    wireEvents();
  };

  const renderCoursesCatalog = () => `
    <div class="sm-learn-card" style="margin-bottom:16px;">
      <div class="sm-learn-grid sm-learn-grid-3">
        <input id="sm-learn-search" class="sm-learn-input" type="search" value="${escapeHtml(searchQuery)}" placeholder="Search courses or topics..." />
        <select id="sm-learn-level" class="sm-learn-select">
          <option value="">All Levels (Beginner / Intermediate / Advanced)</option>
          <option value="beginner" ${selectedLevel === "beginner" ? "selected" : ""}>Beginner</option>
          <option value="intermediate" ${selectedLevel === "intermediate" ? "selected" : ""}>Intermediate</option>
          <option value="advanced" ${selectedLevel === "advanced" ? "selected" : ""}>Advanced</option>
        </select>
        <select id="sm-learn-category" class="sm-learn-select">
          <option value="">All 15 Categories</option>
          ${coursesData.categories
            .map(
              (c) => `<option value="${escapeHtml(c.slug)}" ${selectedCategory === c.slug ? "selected" : ""}>${escapeHtml(c.title)}</option>`
            )
            .join("")}
        </select>
      </div>
    </div>

    ${
      coursesData.courses.length
        ? `<div class="sm-learn-grid sm-learn-grid-3">
            ${coursesData.courses
              .map(
                (c) => `
              <div class="sm-learn-catalog-card" data-open-course="${escapeHtml(c.slug)}">
                <div>
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:8px;">
                    <span class="sm-learn-badge">${escapeHtml(c.level)}</span>
                    <span class="sm-learn-badge sm-learn-badge-info">${escapeHtml(c.review_status)}</span>
                  </div>
                  <h4 style="font-size:16px;margin-bottom:6px;">${escapeHtml(c.title)}</h4>
                  <p style="font-size:13px;color:var(--sm-muted);margin:0 0 10px;">${escapeHtml(c.summary)}</p>
                </div>
                <div>
                  <div class="sm-learn-progress-bar" style="margin-bottom:6px;">
                    <div class="sm-learn-progress-fill" style="width:${c.progress_percent}%"></div>
                  </div>
                  <div style="display:flex;justify-content:space-between;font-size:12px;color:var(--sm-muted);">
                    <span>${c.completed_lessons}/${c.total_lessons} lessons</span>
                    <span>${c.estimated_minutes} min</span>
                  </div>
                </div>
              </div>`
              )
              .join("")}
          </div>`
        : `<div class="sm-learn-card">${escapeHtml(t(dict, "common.empty"))}</div>`
    }
  `;

  const renderCourseOutline = () => `
    <div class="sm-learn-card">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px;">
        <button class="sm-learn-btn sm-learn-btn-ghost sm-learn-btn-sm" id="sm-back-courses">← Back to Courses</button>
        <div style="display:flex;gap:8px;align-items:center;">
          <span class="sm-learn-badge">${escapeHtml(activeCourse.level)}</span>
          <span class="sm-learn-badge sm-learn-badge-info">${escapeHtml(t(dict, "common.review_status"))}: ${escapeHtml(activeCourse.review_status)}</span>
        </div>
      </div>
      <h2 style="font-size:22px;margin-bottom:6px;">${escapeHtml(activeCourse.title)}</h2>
      <p style="font-size:14px;color:var(--sm-muted);margin-bottom:14px;">${escapeHtml(activeCourse.summary)}</p>
      <div class="sm-learn-progress-bar" style="margin-bottom:14px;">
        <div class="sm-learn-progress-fill" style="width:${activeCourse.progress_percent}%"></div>
      </div>
      ${
        activeCourse.certificate
          ? `<div class="sm-learn-banner"><strong>Completion Certificate Earned:</strong> ${escapeHtml(activeCourse.certificate.certificate_code)} (${escapeHtml(activeCourse.certificate.learner_name)})</div>`
          : ""
      }
      ${activeCourse.chapters
        .map(
          (ch) => `
        <div style="margin-top:16px;">
          <h4 style="font-size:15px;margin-bottom:10px;">${escapeHtml(ch.title)}</h4>
          <div class="sm-learn-grid sm-learn-grid-2">
            ${ch.lessons
              .map(
                (lsn) => `
              <div class="sm-learn-catalog-card" data-open-lesson="${escapeHtml(lsn.slug)}">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
                  <span class="sm-learn-badge ${lsn.completed ? "sm-learn-badge-lime" : ""}">${lsn.completed ? "✓ Completed" : `${lsn.reading_minutes} min read`}</span>
                  <span style="font-size:11px;color:var(--sm-muted);">${escapeHtml(lsn.translation_review_status)}</span>
                </div>
                <h4 style="font-size:15px;">${escapeHtml(lsn.title)}</h4>
                <p style="font-size:13px;color:var(--sm-muted);margin:0;">${escapeHtml(lsn.summary)}</p>
              </div>`
              )
              .join("")}
          </div>
        </div>`
        )
        .join("")}
      <div style="margin-top:18px;">
        <button class="sm-learn-btn sm-learn-btn-primary sm-learn-btn-sm" id="sm-course-quiz">Take ${escapeHtml(activeCourse.topic_id)} Chapter Quiz</button>
      </div>
    </div>
  `;

  const renderLessonReader = () => `
    <div class="sm-learn-card">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:14px;">
        <button class="sm-learn-btn sm-learn-btn-ghost sm-learn-btn-sm" id="sm-back-course">← Back to Course</button>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <span class="sm-learn-badge">${activeLesson.reading_minutes} min read</span>
          <span class="sm-learn-badge sm-learn-badge-info">${escapeHtml(activeLesson.translation_review_status)}</span>
          <button class="sm-learn-btn sm-learn-btn-secondary sm-learn-btn-sm" id="sm-lesson-bookmark">${escapeHtml(activeLesson.bookmarked ? t(dict, "learn.bookmarked") : t(dict, "learn.bookmark"))}</button>
          <button class="sm-learn-btn sm-learn-btn-ghost sm-learn-btn-sm" id="sm-lesson-ai">${escapeHtml(t(dict, "common.ask_ai"))}</button>
        </div>
      </div>

      <h2 style="font-size:24px;margin-bottom:8px;">${escapeHtml(activeLesson.title)}</h2>
      <p style="color:var(--sm-muted);font-size:14px;margin-bottom:16px;">${escapeHtml(activeLesson.summary)}</p>

      <div style="line-height:1.7;font-size:15px;white-space:pre-line;margin-bottom:18px;">${escapeHtml(activeLesson.content_markdown)}</div>

      <div class="sm-learn-banner" style="margin-bottom:16px;">
        <strong>${escapeHtml(t(dict, "learn.indian_example"))}:</strong> ${escapeHtml(activeLesson.indian_example)}
      </div>

      ${
        activeLesson.key_takeaways?.length
          ? `<div style="margin-bottom:16px;">
              <h4 style="margin-bottom:8px;">${escapeHtml(t(dict, "learn.takeaways"))}</h4>
              <ul style="margin:0 0 0 18px;line-height:1.6;font-size:14px;">
                ${activeLesson.key_takeaways.map((k) => `<li>${escapeHtml(k)}</li>`).join("")}
              </ul>
            </div>`
          : ""
      }

      ${
        activeLesson.interactive_exercise?.question
          ? `<div class="sm-learn-card" style="background:var(--sm-bg);margin-bottom:16px;">
              <h4 style="margin-bottom:6px;">${escapeHtml(t(dict, "learn.exercise"))}</h4>
              <p style="margin:0 0 10px;font-size:14px;">${escapeHtml(activeLesson.interactive_exercise.question)}</p>
              <button class="sm-learn-btn sm-learn-btn-secondary sm-learn-btn-sm" id="sm-reveal-ex">${showExerciseAnswer ? "Hide Answer" : "Reveal Answer"}</button>
              ${showExerciseAnswer ? `<p style="margin:10px 0 0;font-weight:600;color:var(--sm-positive);">${escapeHtml(activeLesson.interactive_exercise.answer)}</p>` : ""}
            </div>`
          : ""
      }

      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;">
        <button class="sm-learn-btn sm-learn-btn-primary" id="sm-lesson-complete" ${activeLesson.completed ? "disabled" : ""}>
          ${escapeHtml(activeLesson.completed ? `✓ ${t(dict, "learn.completed")}` : t(dict, "learn.mark_complete"))}
        </button>
        ${
          activeLesson.related_calculator
            ? `<button class="sm-learn-btn sm-learn-btn-secondary" id="sm-lesson-calc">${escapeHtml(t(dict, "learn.open_calculator"))}</button>`
            : ""
        }
        <button class="sm-learn-btn sm-learn-btn-ghost" id="sm-lesson-quiz">Take Topic Quiz</button>
      </div>
    </div>
  `;

  const renderDictionaryBody = () => {
    const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");
    return `
      <div class="sm-learn-card" style="margin-bottom:16px;">
        <input id="sm-dict-search" class="sm-learn-input" type="search" value="${escapeHtml(dictQuery)}" placeholder="Instant search 100+ terms (Inflation, Repo Rate, SIP, NAV, EPS, P/E, Demat)..." />
        <div class="sm-learn-alpha-bar">
          <button class="sm-learn-alpha-btn ${dictLetter === "" ? "is-active" : ""}" data-letter="">All</button>
          ${alphabet
            .map(
              (l) => `<button class="sm-learn-alpha-btn ${dictLetter === l ? "is-active" : ""}" data-letter="${l}">${l}</button>`
            )
            .join("")}
        </div>
      </div>

      ${
        selectedTermDetail
          ? `<div class="sm-learn-card" style="margin-bottom:16px;border-color:var(--sm-primary);">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
                <h3>${escapeHtml(selectedTermDetail.term)} (${escapeHtml(selectedTermDetail.term_en)})</h3>
                <button class="sm-learn-btn sm-learn-btn-ghost sm-learn-btn-sm" id="sm-dict-close">Close</button>
              </div>
              <p style="margin:8px 0;font-size:15px;">${escapeHtml(selectedTermDetail.definition)}</p>
              <div class="sm-learn-banner"><strong>Example:</strong> ${escapeHtml(selectedTermDetail.example)}</div>
              <div class="sm-learn-grid sm-learn-grid-2" style="margin-top:10px;font-size:13px;">
                <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Hindi (हिन्दी)</div><div><strong>${escapeHtml(selectedTermDetail.translations?.hi?.term || "")}</strong>: ${escapeHtml(selectedTermDetail.translations?.hi?.definition || "")}</div></div>
                <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Gujarati (ગુજરાતી)</div><div><strong>${escapeHtml(selectedTermDetail.translations?.gu?.term || "")}</strong>: ${escapeHtml(selectedTermDetail.translations?.gu?.definition || "")}</div></div>
              </div>
              <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;">
                ${selectedTermDetail.related_lesson_slug ? `<button class="sm-learn-btn sm-learn-btn-secondary sm-learn-btn-sm" data-dict-lesson="${escapeHtml(selectedTermDetail.related_lesson_slug)}">Open Related Lesson</button>` : ""}
                ${selectedTermDetail.related_calculator ? `<button class="sm-learn-btn sm-learn-btn-primary sm-learn-btn-sm" data-dict-calc="${escapeHtml(selectedTermDetail.related_calculator)}">Try Calculator</button>` : ""}
              </div>
            </div>`
          : ""
      }

      ${
        dictionaryTerms.length
          ? `<div class="sm-learn-grid sm-learn-grid-3">
              ${dictionaryTerms
                .map(
                  (term) => `
                <div class="sm-learn-catalog-card" data-pick-term="${escapeHtml(term.term_slug)}">
                  <div>
                    <span class="sm-learn-badge">${escapeHtml(term.topic_id)}</span>
                    <h4 style="margin-top:8px;font-size:16px;">${escapeHtml(term.term)}</h4>
                    <p style="font-size:13px;color:var(--sm-muted);margin:6px 0 0;">${escapeHtml(term.definition)}</p>
                  </div>
                  <div style="font-size:12px;color:var(--sm-primary);font-weight:600;">View EN / HI / GU & Example →</div>
                </div>`
                )
                .join("")}
            </div>`
          : `<div class="sm-learn-card">${escapeHtml(t(dict, "common.empty"))}</div>`
      }
    `;
  };

  const renderBookmarksBody = () => {
    if (!bookmarks.length) {
      return `<div class="sm-learn-card">No bookmarked lessons yet. Open any lesson and click Bookmark.</div>`;
    }
    return `
      <div class="sm-learn-grid sm-learn-grid-3">
        ${bookmarks
          .map(
            (b) => `
          <div class="sm-learn-catalog-card" data-bm-lesson="${escapeHtml(b.slug)}">
            <div>
              <span class="sm-learn-badge">${escapeHtml(b.topic_id)}</span>
              <h4 style="margin-top:8px;">${escapeHtml(b.title)}</h4>
            </div>
            <div style="font-size:12px;color:var(--sm-primary);font-weight:600;">Resume Lesson →</div>
          </div>`
          )
          .join("")}
      </div>`;
  };

  const wireEvents = () => {
    container.querySelector("#sm-learn-clear-topic")?.addEventListener("click", () => navigate("/learn"));
    container.querySelectorAll("[data-ltab]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        activeTab = btn.dataset.ltab;
        if (activeTab === "dictionary") await loadDictionary();
        if (activeTab === "bookmarks") await loadBookmarks();
        render();
      });
    });

    container.querySelector("#sm-learn-search")?.addEventListener("input", async (e) => {
      searchQuery = e.target.value;
      await loadInitial();
    });
    container.querySelector("#sm-learn-level")?.addEventListener("change", async (e) => {
      selectedLevel = e.target.value;
      await loadInitial();
    });
    container.querySelector("#sm-learn-category")?.addEventListener("change", async (e) => {
      selectedCategory = e.target.value;
      await loadInitial();
    });

    container.querySelectorAll("[data-open-course]").forEach((el) => {
      el.addEventListener("click", () => openCourse(el.dataset.openCourse));
    });
    container.querySelectorAll("[data-open-lesson]").forEach((el) => {
      el.addEventListener("click", () => openLesson(el.dataset.openLesson));
    });
    container.querySelectorAll("[data-bm-lesson]").forEach((el) => {
      el.addEventListener("click", async () => {
        activeTab = "courses";
        await openLesson(el.dataset.bmLesson);
      });
    });

    container.querySelector("#sm-back-courses")?.addEventListener("click", () => {
      activeCourse = null;
      render();
    });
    container.querySelector("#sm-back-course")?.addEventListener("click", () => {
      activeLesson = null;
      if (activeCourse) render();
      else loadInitial();
    });
    container.querySelector("#sm-course-quiz")?.addEventListener("click", () => {
      navigate(`/quiz/${activeCourse.topic_id}`);
    });
    container.querySelector("#sm-lesson-quiz")?.addEventListener("click", () => {
      navigate(`/quiz/${activeLesson.topic_id}`);
    });
    container.querySelector("#sm-lesson-calc")?.addEventListener("click", () => {
      navigate(`/calculators/${activeLesson.related_calculator}`);
    });
    container.querySelector("#sm-lesson-ai")?.addEventListener("click", () => {
      if (typeof openChat === "function") {
        openChat({ type: "lesson", id: activeLesson.id, slug: activeLesson.slug, topic: activeLesson.topic_id });
      }
    });
    container.querySelector("#sm-reveal-ex")?.addEventListener("click", () => {
      showExerciseAnswer = !showExerciseAnswer;
      render();
    });
    container.querySelector("#sm-lesson-complete")?.addEventListener("click", async () => {
      try {
        const res = await apiFetch(`${apiBase.learning}/lessons/${activeLesson.id}/complete`, {
          method: "POST",
          signal,
          body: JSON.stringify({ progress_percent: 100 }),
        });
        activeLesson.completed = true;
        notify(`Lesson completed! +${res.data.xp_awarded_now} XP`, "success");
        render();
      } catch (err) {
        notify(err.message || "Sign in required to track lesson progress.", "error");
      }
    });
    container.querySelector("#sm-lesson-bookmark")?.addEventListener("click", async () => {
      try {
        if (activeLesson.bookmarked) {
          await apiFetch(`${apiBase.learning}/bookmarks/${activeLesson.id}`, { method: "DELETE", signal });
          activeLesson.bookmarked = false;
          notify("Bookmark removed.", "info");
        } else {
          await apiFetch(`${apiBase.learning}/bookmarks`, {
            method: "POST",
            signal,
            body: JSON.stringify({ lesson_id: activeLesson.id }),
          });
          activeLesson.bookmarked = true;
          notify("Lesson bookmarked.", "success");
        }
        render();
      } catch (err) {
        notify(err.message || "Sign in required to bookmark lessons.", "error");
      }
    });

    container.querySelector("#sm-dict-search")?.addEventListener("input", async (e) => {
      dictQuery = e.target.value;
      await loadDictionary();
      render();
    });
    container.querySelectorAll("[data-letter]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        dictLetter = btn.dataset.letter;
        await loadDictionary();
        render();
      });
    });
    container.querySelectorAll("[data-pick-term]").forEach((el) => {
      el.addEventListener("click", () => {
        selectedTermDetail = dictionaryTerms.find((x) => x.term_slug === el.dataset.pickTerm) || null;
        render();
      });
    });
    container.querySelector("#sm-dict-close")?.addEventListener("click", () => {
      selectedTermDetail = null;
      render();
    });
    container.querySelectorAll("[data-dict-lesson]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        activeTab = "courses";
        await openLesson(btn.dataset.dictLesson);
      });
    });
    container.querySelectorAll("[data-dict-calc]").forEach((btn) => {
      btn.addEventListener("click", () => navigate(`/calculators/${btn.dataset.dictCalc}`));
    });
  };

  await loadInitial();
}
