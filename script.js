
const API_BASE_URL = "https://findnest-backend-8gge.onrender.com";

console.log("FindNest status tracking script loaded!");

const itemContainer = document.getElementById("itemContainer");

const ITEM_STATUSES = ["Active", "Matched", "Returned"];

// IMAGE URL

function getImageUrl(imagePath) {
    if (!imagePath) return null;

    if (
        imagePath.startsWith("http://") ||
        imagePath.startsWith("https://")
    ) {
        return imagePath;
    }

    return `${API_BASE_URL}/uploads/${imagePath}`;
}


// CREATE ITEM CARD

function createItemCard(item, itemType) {

    const card = document.createElement("div");
    card.className = "item-card";
    card.dataset.category = (item.category || "").toLowerCase();

    const heading = document.createElement("h3");
    heading.textContent = item.item_name || "Unnamed Item";

    const typeLabel = document.createElement("p");
    typeLabel.className = "item-type";
    typeLabel.textContent = itemType === "lost" ? "Lost Item" : "Found Item";

    const status = item.status || "Active";

    const statusBadge = document.createElement("span");
    statusBadge.className = `item-status status-${status.toLowerCase()}`;
    statusBadge.textContent = status;

    const statusWrapper = document.createElement("div");
    statusWrapper.className = "status-wrapper";
    statusWrapper.appendChild(statusBadge);

    const category = document.createElement("p");
    category.textContent =
        `Category: ${item.category || "Not specified"}`;

    const location = document.createElement("p");
    location.textContent =
        `Location: ${item.location || "Not specified"}`;

    const description = document.createElement("p");
    description.textContent =
        item.description || "No description available.";

    card.append(
        heading,
        typeLabel,
        statusWrapper,
        category,
        location,
        description
    );

    // IMAGE

    if (item.image_path) {
        const image = document.createElement("img");

        image.src = getImageUrl(item.image_path);
        image.alt = item.item_name || "Item image";
        image.className = "item-image";

        image.onerror = () => image.remove();

        card.appendChild(image);
    }

    // STATUS UPDATE CONTROLS

    const statusControls = document.createElement("div");
    statusControls.className = "status-controls";

    const statusLabel = document.createElement("label");
    statusLabel.textContent = "Update status";

    const statusSelect = document.createElement("select");
    statusSelect.className = "status-select";
    statusSelect.setAttribute("aria-label", "Select item status");

    ITEM_STATUSES.forEach(option => {
        const optionElement = document.createElement("option");
        optionElement.value = option;
        optionElement.textContent = option;

        if (option === status) {
            optionElement.selected = true;
        }

        statusSelect.appendChild(optionElement);
    });

    const saveButton = document.createElement("button");
    saveButton.type = "button";
    saveButton.className = "status-save-button";
    saveButton.textContent = "Save Status";

    saveButton.addEventListener("click", async () => {

        const newStatus = statusSelect.value;

        saveButton.disabled = true;
        saveButton.textContent = "Saving...";

        try {
            const response = await fetch(
                `${API_BASE_URL}/api/items/${itemType}/${item.id}/status`,
                {
                    method: "PATCH",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        status: newStatus
                    })
                }
            );

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.error || "Could not update status."
                );
            }

            alert("Item status updated successfully!");

            await loadItems();

        } catch (error) {
            console.error("Status update error:", error);
            alert(error.message || "Unable to update status.");

            saveButton.disabled = false;
            saveButton.textContent = "Save Status";
        }
    });

    statusControls.append(
        statusLabel,
        statusSelect,
        saveButton
    );

    card.appendChild(statusControls);

    // CONTACT FINDER

    if (itemType === "found" && item.email) {

        const contact = document.createElement("a");

        contact.textContent = "Contact Finder";
        contact.className = "contact-button";

        contact.href =
            `mailto:${encodeURIComponent(item.email)}?subject=${encodeURIComponent(
                "FindNest: " + item.item_name
            )}`;

        card.appendChild(contact);
    }

    return card;
}


// LOAD ALL ITEMS

async function loadItems() {

    if (!itemContainer) return;

    try {
        const response = await fetch(`${API_BASE_URL}/api/items`);

        if (!response.ok) {
            throw new Error("Could not load items.");
        }

        const data = await response.json();

        itemContainer.innerHTML = "";

        const lostItems = data.lost_items || [];
        const foundItems = data.found_items || [];

        lostItems.forEach(item => {
            itemContainer.appendChild(
                createItemCard(item, "lost")
            );
        });

        foundItems.forEach(item => {
            itemContainer.appendChild(
                createItemCard(item, "found")
            );
        });

        filterItems();

    } catch (error) {
        console.error("Loading items error:", error);

        itemContainer.innerHTML =
            "<p>Unable to load items. Please check your backend connection.</p>";
    }
}


// AUTOMATIC MATCHING

async function displayMatches(lostItemId) {

    const matchSection =
        document.getElementById("matchSection");

    const matchContainer =
        document.getElementById("matchContainer");

    if (!matchSection || !matchContainer) {
        console.error("Matching section or match container not found.");
        return;
    }

    matchSection.style.display = "block";

    matchContainer.innerHTML =
        "<p>Searching for possible matches...</p>";

    try {
        const response = await fetch(
            `${API_BASE_URL}/api/matches/${lostItemId}`
        );

        if (!response.ok) {
            throw new Error("Matching request failed.");
        }

        const data = await response.json();

        matchContainer.innerHTML = "";

        if (!data.matches || data.matches.length === 0) {

            matchContainer.innerHTML =
                "<p>No possible matches found yet. Your lost item has still been listed on FindNest.</p>";

            matchSection.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

            return;
        }

        data.matches.forEach(match => {

            const card = document.createElement("div");
            card.className = "match-card";

            const heading = document.createElement("h3");
            heading.textContent = match.item_name || "Unnamed Item";

            const score = document.createElement("p");
            score.className = "match-score";
            score.textContent =
                `Match score: ${match.match_score}/100`;

            const category = document.createElement("p");
            category.textContent =
                `Category: ${match.category || "Not specified"}`;

            const location = document.createElement("p");
            location.textContent =
                `Location: ${match.location || "Not specified"}`;

            const description = document.createElement("p");
            description.textContent =
                match.description || "No description available.";

            card.append(
                heading,
                score,
                category,
                location,
                description
            );

            if (match.image_path) {

                const image = document.createElement("img");

                image.src = getImageUrl(match.image_path);
                image.alt = match.item_name || "Matched item";
                image.className = "item-image";

                image.onerror = () => image.remove();

                card.appendChild(image);
            }

            if (match.email) {

                const contact = document.createElement("a");

                contact.textContent = "Contact Finder";
                contact.className = "contact-button";

                contact.href =
                    `mailto:${encodeURIComponent(match.email)}?subject=${encodeURIComponent(
                        "FindNest: " + match.item_name
                    )}`;

                card.appendChild(contact);
            }

            matchContainer.appendChild(card);
        });

        matchSection.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });

    } catch (error) {

        console.error("Matching error:", error);

        matchSection.style.display = "block";

        matchContainer.innerHTML =
            "<p>Unable to check possible matches right now. Your lost item has still been reported.</p>";
    }
}


// REPORT LOST ITEM

const lostForm = document.getElementById("lostForm");

if (lostForm) {

    lostForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const lostItem = {
            item_name: document.getElementById("lostItemName").value.trim(),
            category: document.getElementById("lostCategory").value,
            location: document.getElementById("lostLocation").value.trim(),
            description: document.getElementById("lostDescription").value.trim()
        };

        if (!lostItem.item_name) {
            alert("Please enter an item name.");
            return;
        }

        try {

            const response = await fetch(
                `${API_BASE_URL}/api/lost-items`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(lostItem)
                }
            );

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.error || "Unable to submit lost item."
                );
            }

            alert("Lost item reported successfully!");

            lostForm.reset();

            await loadItems();

            const lostItemId =
                result.id || result.lost_item?.id;

            if (lostItemId) {
                await displayMatches(lostItemId);
            }

        } catch (error) {

            console.error("Lost item submission error:", error);

            alert(
                error.message || "Could not submit your lost item."
            );
        }
    });
}


// REPORT FOUND ITEM

const foundForm = document.getElementById("reportForm");

if (foundForm) {

    foundForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const formData = new FormData();

        formData.append(
            "item_name",
            document.getElementById("itemName").value.trim()
        );

        formData.append(
            "category",
            document.getElementById("category").value
        );

        formData.append(
            "location",
            document.getElementById("location").value.trim()
        );

        formData.append(
            "description",
            document.getElementById("description").value.trim()
        );

        formData.append(
            "email",
            document.getElementById("contact").value.trim()
        );

        const imageFile =
            document.getElementById("itemPhoto").files[0];

        if (imageFile) {
            formData.append("itemPhoto", imageFile);
        }

        try {

            const response = await fetch(
                `${API_BASE_URL}/api/found-items`,
                {
                    method: "POST",
                    body: formData
                }
            );

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.error || "Unable to submit found item."
                );
            }

            alert("Found item reported successfully!");

            foundForm.reset();

            await loadItems();

        } catch (error) {

            console.error("Found item submission error:", error);

            alert(
                error.message || "Could not submit your found item."
            );
        }
    });
}


// SEARCH AND CATEGORY FILTER

const searchInput =
    document.getElementById("searchInput");

const categoryFilter =
    document.getElementById("categoryFilter");

function filterItems() {

    if (!itemContainer) return;

    const searchTerm = searchInput
        ? searchInput.value.toLowerCase().trim()
        : "";

    const selectedCategory = categoryFilter
        ? categoryFilter.value.toLowerCase()
        : "all";

    document.querySelectorAll(".item-card").forEach(card => {

        const text = card.textContent.toLowerCase();
        const category = card.dataset.category;

        const matchesSearch = text.includes(searchTerm);

        const matchesCategory =
            selectedCategory === "all" ||
            category === selectedCategory;

        card.style.display =
            matchesSearch && matchesCategory ? "" : "none";
    });
}

if (searchInput) {
    searchInput.addEventListener("input", filterItems);
}

if (categoryFilter) {
    categoryFilter.addEventListener("change", filterItems);
}


// CHATBOT

const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const chatMessages = document.getElementById("chatMessages");

if (chatForm && chatInput && chatMessages) {

    chatForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const message = chatInput.value.trim();

        if (!message) return;

        const userMessage = document.createElement("p");
        userMessage.textContent = `You: ${message}`;

        chatMessages.appendChild(userMessage);

        chatInput.value = "";

        try {

            const response = await fetch(
                `${API_BASE_URL}/api/chat`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({ message })
                }
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Chat request failed.");
            }

            const botMessage = document.createElement("p");

            botMessage.textContent =
                `FindNest Assistant: ${data.reply || "How else can I help?"}`;

            chatMessages.appendChild(botMessage);

        } catch (error) {

            console.error("Chat error:", error);

            const botMessage = document.createElement("p");

            botMessage.textContent =
                "FindNest Assistant: Sorry, something went wrong.";

            chatMessages.appendChild(botMessage);
        }

        chatMessages.scrollTop = chatMessages.scrollHeight;
    });
}


// INITIAL LOAD

loadItems();
