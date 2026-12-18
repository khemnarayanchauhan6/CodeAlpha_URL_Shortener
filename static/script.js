const form = document.querySelector("#shorten-form");
const urlInput = document.querySelector("#url-input");
const shortenButton = document.querySelector("#shorten-button");
const formMessage = document.querySelector("#form-message");
const resultPanel = document.querySelector("#result-panel");
const shortenedUrl = document.querySelector("#shortened-url");
const copyButton = document.querySelector("#copy-button");
const copyMessage = document.querySelector("#copy-message");

function showMessage(element, message, kind) {
    element.textContent = message;
    element.className = `${element.id === "copy-message" ? "copy-message" : "form-message"} ${kind}`;
}

function isValidHttpUrl(value) {
    try {
        const parsedUrl = new URL(value);
        return (parsedUrl.protocol === "http:" || parsedUrl.protocol === "https:")
            && Boolean(parsedUrl.hostname);
    } catch {
        return false;
    }
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const url = urlInput.value.trim();

    resultPanel.hidden = true;
    formMessage.textContent = "";
    formMessage.className = "form-message";

    if (!url) {
        showMessage(formMessage, "Please enter a URL to shorten.", "error");
        urlInput.focus();
        return;
    }

    if (!isValidHttpUrl(url)) {
        showMessage(formMessage, "Enter a valid URL that starts with http:// or https://.", "error");
        urlInput.focus();
        return;
    }

    shortenButton.disabled = true;
    shortenButton.querySelector(".button-label").textContent = "Shortening…";

    try {
        const response = await fetch("/api/shorten", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url }),
        });
        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Something went wrong. Please try again.");
        }

        shortenedUrl.href = result.shortened_url;
        shortenedUrl.textContent = result.shortened_url;
        resultPanel.hidden = false;
        copyMessage.textContent = "";
        showMessage(formMessage, "Your short link has been created.", "success");
    } catch (error) {
        showMessage(formMessage, error.message || "Unable to reach the server. Please try again.", "error");
    } finally {
        shortenButton.disabled = false;
        shortenButton.querySelector(".button-label").textContent = "Shorten URL";
    }
});

copyButton.addEventListener("click", async () => {
    const value = shortenedUrl.href;
    try {
        if (navigator.clipboard && window.isSecureContext) {
            await navigator.clipboard.writeText(value);
        } else {
            const temporaryInput = document.createElement("textarea");
            temporaryInput.value = value;
            temporaryInput.setAttribute("readonly", "");
            temporaryInput.style.position = "fixed";
            temporaryInput.style.opacity = "0";
            document.body.appendChild(temporaryInput);
            temporaryInput.select();
            const copied = document.execCommand("copy");
            temporaryInput.remove();
            if (!copied) {
                throw new Error("Copying is not supported by this browser.");
            }
        }
        copyButton.innerHTML = "<span aria-hidden=\"true\">✓</span> Copied";
        showMessage(copyMessage, "Copied to your clipboard.", "success");
        window.setTimeout(() => {
            copyButton.innerHTML = "<span aria-hidden=\"true\">▢</span> Copy";
        }, 1800);
    } catch (error) {
        showMessage(copyMessage, error.message || "Could not copy the link. Please copy it manually.", "error");
    }
});
