const questionInput = document.querySelector("#question-input");
const sendButton = document.querySelector("#send-button");
const statusText = document.querySelector("#status");
const answerBox = document.querySelector("#answer");
const exampleBtns = document.querySelectorAll(".example-btn");
const themeToggle = document.querySelector("#theme-toggle");
const html = document.documentElement;

// 테마 초기화
const savedTheme = localStorage.getItem("theme") || "dark";
html.setAttribute("data-theme", savedTheme);
updateThemeButton(savedTheme);

themeToggle.addEventListener("click", () => {
    const currentTheme = html.getAttribute("data-theme");
    const newTheme = currentTheme === "dark" ? "light" : "dark";
    html.setAttribute("data-theme", newTheme);
    localStorage.setItem("theme", newTheme);
    updateThemeButton(newTheme);
});

function updateThemeButton(theme) {
    if (theme === "dark") {
        themeToggle.innerHTML = '<i class="fas fa-moon"></i> 다크';
    } else {
        themeToggle.innerHTML = '<i class="fas fa-sun"></i> 라이트';
    }
}

async function sendQuestion() {
    const question = questionInput.value.trim();

    if (question === "") {
        statusText.textContent = "질문을 입력하세요.";
        return;
    }

    statusText.innerHTML = '<i class="fas fa-spinner spinner"></i> 빌드를 검색하는 중...';
    answerBox.innerHTML = "";
    answerBox.classList.add("loading");
    sendButton.disabled = true;

    const requestData = { question: question };

    try {
        const response = await fetch("/ask", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(requestData)
        });

        const responseData = await response.json();

        if (!response.ok) {
            throw new Error("서버 요청에 실패했습니다.");
        }

        statusText.innerHTML = '<i class="fas fa-check"></i> 응답 완료';
        answerBox.classList.remove("loading");

        // 마크다운을 HTML로 변환
        answerBox.innerHTML = marked.parse(responseData.answer);
    } catch (error) {
        console.error("요청 오류:", error);
        statusText.innerHTML = '<i class="fas fa-exclamation-triangle"></i> 오류 발생';
        answerBox.classList.remove("loading");
        answerBox.textContent = error.message;
    } finally {
        sendButton.disabled = false;
    }
}

sendButton.addEventListener("click", sendQuestion);

questionInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
        sendQuestion();
    }
});

exampleBtns.forEach(btn => {
    btn.addEventListener("click", function() {
        questionInput.value = this.dataset.q;
        sendQuestion();
    });
});