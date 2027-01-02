## 2027-01-02: Keep the shared app tokens readable

- Change the text color on rust sidebar buttons from white to navy in the shared token block. White was 3.8:1 in light mode and 2.8:1 in dark mode. No page or app uses this token yet, so nothing looks different.
- Test the contrast of each color with its own text color, and of body, muted and rust text on the page, card, popover and muted surfaces. White on the dark-mode red stays at 4.05:1 and is listed in the test as a known exception.
