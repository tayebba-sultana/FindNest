```javascript
const API_BASE_URL = "https://findnest-backend-8gge.onrender.com";

const itemContainer = document.getElementById("itemContainer");


// CREATE ITEM CARDS
function createItemCard(item, status, imageUrl = null) {

    const itemCard = document.createElement("div");
    itemCard.className = "item-card";

    const nameHeading = document.createElement("h3");
    nameHeading.textContent = item.item_name;
    itemCard.appendChild(nameHeading);

    const categoryText = document.createElement("p");
    categoryText.textContent = "Category: " + item.category;
    itemCard.appendChild(categoryText);

    const locationText = document.createElement("p");
    locationText.textContent = "Location: " + item.location;
    itemCard.appendChild(locationText);

    const descriptionText = document.createElement("p");
    descriptionText.textContent = item.description;
    itemCard.appendChild(descriptionText);

    const statusText = document.createElement("span");
    statusText.className = "item-status";
    statusText.textContent = status;
    itemCard.appendChild(statusText);

    if (status === "Found" && item.email) {
        const contactButton = document.createElement("a");
        contactButton.textContent = "Contact Finder";
        contactButton.href = "mailto:" + item.email;
        contactButton.className = "contact-button";
        itemCard.appendChild(contactButton);
    }

    // DISPLAY ITEM IMAGE
    if (imageUrl) {
        const image = document.createElement("img");
        image.src = imageUrl;
        image.alt = item.item_name;
        image.style.width = "100%";
        image.style.borderRadius = "8px";
        image.style.objectFit = "cover";
        image.style.maxHeight = "250px";

        image.onerror = function() {
            console.error("Unable to load image:", imageUrl);
            image.remove();
        };

        itemCard.appendChild(image);
    }

    itemCard.dataset.itemName = item.item_name.toLowerCase();
    itemCard.dataset.category = item.category;

    return itemCard;
}


// LOAD ITEMS FROM DATABASE
async function loadItems() {

    try {
        const response = await fetch(API_BASE_URL + "/api/items");

        if (!response.ok) {
            throw new Error("Unable to load items.");
        }

        const data = await response.json();

        itemContainer.innerHTML = "";

        // LOAD LOST ITEMS
        data.lost_items.forEach(function(item) {
            const card = createItemCard(item, "Lost");
            itemContainer.appendChild(card);
        });

        // LOAD FOUND ITEMS
        data.found_items.forEach(function(item) {

            let imageUrl = null;

            if (item.image_path) {

                // Cloudinary images already have complete URLs
                if (item.image_path.startsWith("http")) {
                    imageUrl = item.image_path;
                }

                // Older images stored locally
                else {
                    imageUrl = API_BASE_URL + "/uploads/" + item.image_path;
                }
            }

            const card = createItemCard(item, "Found", imageUrl);
            itemContainer.appendChild(card);
        });

        filterItems();

    } catch (error) {
        console.error("Error loading items:", error);
    }
}


// REPORT A FOUND ITEM
const reportForm = document.getElementById("reportForm");

reportForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    const itemName = document.getElementById("itemName").value;
    const category = document.getElementById("category").value;
    const location = document.getElementById("location").value;
    const description = document.getElementById("description").value;
    const contact = document.getElementById("contact").value;

    const photoFile = document.getElementById("itemPhoto").files[0];

    // PREPARE FORM DATA
    const formData = new FormData();

    formData.append("item_name", itemName);
    formData.append("category", category);
    formData.append("location", location);
    formData.append("description", description);
    formData.append("email", contact);

    if (photoFile) {
        formData.append("itemPhoto", photoFile);
    }

    try {

        const response = await fetch(API_BASE_URL + "/api/found-items", {
            method: "POST",
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Could not report found item.");
        }

        alert("Your item has been reported successfully!");

        reportForm.reset();

        // RELOAD ITEMS FROM DATABASE
        loadItems();

    } catch (error) {
        alert("Error connecting to FindNest backend: " + error.message);
        console.error(error);
    }
});


// REPORT A LOST ITEM
const lostForm = document.getElementById("lostForm");

lostForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    const lostItem = {
        item_name: document.getElementById("lostItemName").value,
        category: document.getElementById("lostCategory").value,
        location: document.getElementById("lostLocation").value,
        description: document.getElementById("lostDescription").value
    };

    try {

        const response = await fetch(API_BASE_URL + "/api/lost-items", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(lostItem)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Could not report lost item.");
        }

        const itemCard = createItemCard(lostItem, "Lost");
        itemContainer.appendChild(itemCard);

        alert("Your lost item report has been submitted!");

        lostForm.reset();
        filterItems();

    } catch (error) {
        alert("Error connecting to FindNest backend: " + error.message);
        console.error(error);
    }
});


// SEARCH AND CATEGORY FILTER
const searchInput = document.getElementById("searchInput");
const categoryFilter = document.getElementById("categoryFilter");

function filterItems() {

    const searchText = searchInput.value.toLowerCase();
    const selectedCategory = categoryFilter.value;

    const itemCards = itemContainer.getElementsByClassName("item-card");

    let visibleItems = 0;

    for (let card of itemCards) {

        const itemName = card.dataset.itemName;
        const category = card.dataset.category;

        const matchesName = itemName.includes(searchText);

        const matchesCategory =
            selectedCategory === "all" ||
            category === selectedCategory;

        if (matchesName && matchesCategory) {
            card.style.display = "block";
            visibleItems++;
        } else {
            card.style.display = "none";
        }
    }

    let noResultsMessage = document.getElementById("noResultsMessage");

    if (visibleItems === 0) {

        if (!noResultsMessage) {
            noResultsMessage = document.createElement("p");
            noResultsMessage.id = "noResultsMessage";
            noResultsMessage.textContent =
                "No items found. Try another search.";

            itemContainer.appendChild(noResultsMessage);
        }

    } else {

        if (noResultsMessage) {
            noResultsMessage.remove();
        }
    }

    console.log("Visible items:", visibleItems);
}

searchInput.addEventListener("input", filterItems);
categoryFilter.addEventListener("change", filterItems);


// AI CHATBOT
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const chatMessages = document.getElementById("chatMessages");

chatForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    const userMessage = chatInput.value.trim();

    if (userMessage === "") return;

    const userBubble = document.createElement("div");
    userBubble.className = "user-message";
    userBubble.textContent = userMessage;
    chatMessages.appendChild(userBubble);

    chatInput.value = "";

    const botBubble = document.createElement("div");
    botBubble.className = "bot-message";
    botBubble.textContent = "Thinking...";
    chatMessages.appendChild(botBubble);

    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {

        const response = await fetch(API_BASE_URL + "/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: userMessage
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Something went wrong.");
        }

        botBubble.textContent = result.reply;

    } catch (error) {

        botBubble.textContent = error.message;
        console.error("Chatbot error:", error);

    }

    chatMessages.scrollTop = chatMessages.scrollHeight;
});


// LOAD DATABASE ITEMS WHEN PAGE OPENS
loadItems();
```
