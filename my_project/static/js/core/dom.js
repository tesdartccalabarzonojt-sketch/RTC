export const select = (selector, root = document) => root.querySelector(selector);

export const selectAll = (selector, root = document) => Array.from(root.querySelectorAll(selector));

/**
 * Parse the JSON payload rendered by Django's `json_script` filter.
 * Returns `null` when the element is missing or the JSON is malformed.
 */
export const readJson = (selector, root = document) => {
    const element = root.querySelector(selector);
    if (!element) {
        return null;
    }
    try {
        return JSON.parse(element.textContent);
    } catch (error) {
        return null;
    }
};

