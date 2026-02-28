let currentLang = localStorage.getItem("language") || "kg";

const translations = {
    kg: {
        subtitle: "Помидор ооруларын аныктоо системасы",
        upload: "Помидор жалбырагынын сүрөтүн жүктөңүз",
        analyze: "Текшерүү",
        loading: "Анализ жүрүп жатат...",
        disease: "Оору",
        confidence: "Ишеним деңгээли"
    },
    ru: {
        subtitle: "Система определения болезней томатов",
        upload: "Загрузите изображение листа томата",
        analyze: "Анализировать",
        loading: "Выполняется анализ...",
        disease: "Болезнь",
        confidence: "Уровень доверия"
    }
};

function toggleLangMenu(){
    document.getElementById("langMenu").classList.toggle("hidden");
}

function setLanguage(lang){
    currentLang = lang;
    localStorage.setItem("language", lang);

    document.getElementById("currentFlag").src =
        lang === "kg" ? "/static/images/kg.jpg" : "/static/images/ru.jpg";

    document.getElementById("currentLangText").innerText =
        lang === "kg" ? "Кыргызча" : "Русский";

    updateLanguage();
    document.getElementById("langMenu").classList.add("hidden");
}

function updateLanguage(){
    document.getElementById("subtitle").innerText =
        translations[currentLang].subtitle;

    document.getElementById("uploadLabel").innerText =
        translations[currentLang].upload;

    document.getElementById("analyzeBtn").innerText =
        translations[currentLang].analyze;

    document.getElementById("loadingText").innerText =
        translations[currentLang].loading;
}

window.addEventListener("DOMContentLoaded", function(){
    setLanguage(currentLang);
});

document.getElementById("imageInput").addEventListener("change", function(){
    const file = this.files[0];
    const preview = document.getElementById("preview");

    if(file){
        preview.src = URL.createObjectURL(file);
        preview.classList.remove("hidden");
    }
});

async function predict(){

    const file = document.getElementById("imageInput").files[0];
    if(!file) return;

    document.getElementById("loading").classList.remove("hidden");
    document.getElementById("result").classList.add("hidden");

    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch("/predict",{
        method:"POST",
        body:formData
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

    document.getElementById("heatmap").src =
        data.heatmap + "?t=" + new Date().getTime();
}

async function loadHistory(){
    const res = await fetch("/history");
    const data = await res.json();

    let html="";
    data.slice(-5).reverse().forEach(i=>{
        html+="<p>• "+i.disease+
        " ("+Math.round(i.confidence*100)+"%)</p>";
    });

    document.getElementById("historyBox").innerHTML=html;
}