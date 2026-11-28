(() => {
    const root = document.documentElement;
    let timer = 0;

    const setTheme = (mode) => {
        const isDark = mode === "true";

        if (isDark) {
            root.setAttribute("data-theme", "dark");
        } else {
            root.removeAttribute("data-theme");
        }
        localStorage.setItem("dark_mode", mode);

        const button = document.querySelector(".dark-mode-btn");
        if (button) {
            button.id = mode === "true" ? "nav-moon-btn" : "nav-sun-btn";
        }

        document.body.dispatchEvent(
            new CustomEvent("reimu:theme-set", {
                detail: { isDark, mode },
            }),
        );
    };

    // 取消“跟随系统”：把 auto/未记录状态固化为当前外观，此后只在明/暗之间切换
    const savedMode = localStorage.getItem("dark_mode");
    if (savedMode !== "true" && savedMode !== "false") {
        const isDark = root.hasAttribute("data-theme")
            ? root.getAttribute("data-theme") === "dark"
            : window.matchMedia("(prefers-color-scheme: dark)").matches;
        const mode = isDark ? "true" : "false";
        localStorage.setItem("dark_mode", mode);

        const button = document.querySelector(".dark-mode-btn");
        if (button) {
            button.id = mode === "true" ? "nav-moon-btn" : "nav-sun-btn";
        }
    }

    // 绕过主题自带的 1s 节流：点击后立即在明/暗两态间切换
    document.addEventListener(
        "click",
        (event) => {
            const button = event.target.closest?.(".dark-mode-btn");
            if (!button) {
                return;
            }

            event.preventDefault();
            event.stopPropagation();

            const isDark = root.getAttribute("data-theme") === "dark";
            setTheme(isDark ? "false" : "true");
        },
        true,
    );

    const finishImageBlur = () => {
        // 强制样式生效后再结束图片模糊动画，避免切换后图片重新模糊 0.8s
        void document.body.offsetHeight;
        document.querySelectorAll("img").forEach((img) => {
            img.getAnimations().forEach((anim) => {
                if (
                    anim.animationName === "blur" ||
                    anim.animationName === "blur-darken"
                ) {
                    anim.finish();
                }
            });
        });
    };

    new MutationObserver(() => {
        root.classList.add("theme-switching");
        window.clearTimeout(timer);
        timer = window.setTimeout(() => {
            root.classList.remove("theme-switching");
            finishImageBlur();
        }, 190);
    }).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
})();
