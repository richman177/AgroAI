let currentLang = localStorage.getItem("language") || "kg";

const translations = {
    kg: {
        subtitle: "Помидор ооруларын аныктоо системасы",
        upload: "Помидор жалбырагынын сүрөтүн жүктөңүз",
        analyze: "Текшерүү",
        loading: "Текшерилип жатат...",
        disease: "Оору",
        confidence: "Ишеним деңгээли",
        treatment: "Дарылоо боюнча сунуш",
        lowConfidence: "⚠ Ишеним деңгээли төмөн. Таза сүрөт жүктөп көрүңүз."
    },
    ru: {
        subtitle: "Система определения болезней томатов",
        upload: "Загрузите изображение листа томата",
        analyze: "Анализировать",
        loading: "Выполняется анализ...",
        disease: "Болезнь",
        confidence: "Уровень доверия",
        treatment: "Рекомендация по лечению",
        lowConfidence: "⚠ Низкая уверенность. Попробуйте загрузить более четкое изображение."
    }
};

const langButton = document.querySelector(".fixed button");
const langMenu = document.getElementById("langMenu");

function toggleLangMenu() {
    langMenu.classList.toggle("hidden");
}

function setLanguage(lang) {

    currentLang = lang;
    localStorage.setItem("language", lang);

    const flag = document.getElementById("currentFlag");
    const text = document.getElementById("currentLangText");

    if (lang === "kg") {
        flag.src = "/static/images/kg.png";
        text.innerText = "Кыргызча";
    } else {
        flag.src = "/static/images/ru.png";
        text.innerText = "Русский";
    }

    langMenu.classList.add("hidden");
    updateLanguage();
}

function updateLanguage() {

    document.getElementById("subtitle").innerText =
        translations[currentLang].subtitle;

    document.getElementById("uploadLabel").innerText =
        translations[currentLang].upload;

    document.getElementById("analyzeBtn").innerText =
        translations[currentLang].analyze;

    document.getElementById("loadingText").innerText =
        translations[currentLang].loading;

    document.getElementById("treatmentTitle").innerText =
        translations[currentLang].treatment;
}

// Сыртка басканда dropdown жабылат
document.addEventListener("click", function (event) {
    if (!event.target.closest(".fixed")) {
        langMenu.classList.add("hidden");
    }
});

// Башында акыркы тилди коюу
window.addEventListener("DOMContentLoaded", function () {
    setLanguage(currentLang);
});

// Preview
document.getElementById("imageInput").addEventListener("change", function () {
    const file = this.files[0];
    const preview = document.getElementById("preview");

    if (file) {
        preview.src = URL.createObjectURL(file);
        preview.classList.remove("hidden");
    }
});

async function predict() {

    const input = document.getElementById("imageInput");
    const file = input.files[0];

    if (!file) return;

    document.getElementById("loading").classList.remove("hidden");
    document.getElementById("result").classList.add("hidden");

    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch("/predict", {
        method: "POST",
        body: formData
    });

    const data = await response.json();

    document.getElementById("loading").classList.add("hidden");
    document.getElementById("result").classList.remove("hidden");

    document.getElementById("disease").innerText =
        translations[currentLang].disease + ": " +
        data.disease[currentLang];

    const confidencePercent = Math.round(data.confidence * 100);

    document.getElementById("confidenceBar").style.width =
        confidencePercent + "%";

    document.getElementById("confidenceText").innerText =
        translations[currentLang].confidence + ": " +
        confidencePercent + "%";

    document.getElementById("confidenceBar").className =
        "h-4 rounded-full transition-all duration-700 " +
        (confidencePercent > 70 ? "bg-green-500" :
         confidencePercent > 40 ? "bg-yellow-400" : "bg-red-500");

    if (confidencePercent < 60) {
        document.getElementById("lowConfidenceWarning").innerText =
            translations[currentLang].lowConfidence;
        document.getElementById("lowConfidenceWarning")
            .classList.remove("hidden");
    } else {
        document.getElementById("lowConfidenceWarning")
            .classList.add("hidden");
    }

    document.getElementById("advice").innerText =
        data.recommendation["advice_" + currentLang];
}
