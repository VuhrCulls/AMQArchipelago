// ==UserScript==
// @name         AP_AnimeMusicQuiz
// @namespace    http://tampermonkey.net/
// @version      0.0.2-alpha
// @description  Archipelago client for Anime Music Quiz
// @author       SakuraPianist
// @match        https://animemusicquiz.com/*
// @match        https://*.animemusicquiz.com/*
// @require      https://github.com/joske2865/AMQ-Scripts/raw/master/common/amqScriptInfo.js
// @downloadURL  https://github.com/VuhrCulls/AMQArchipelago/raw/main/AP_AnimeMusicQuiz.js
// @updateURL    https://github.com/VuhrCulls/AMQArchipelago/raw/main/AP_AnimeMusicQuiz.js
// @top-level-await
// ==/UserScript==

/* TO DO
!! Hint Window !!

##ARCHIPELAGO SIDE (python)##
[WIP]: finally some option groups
[WIP] new quiz types
    - random genre
    - random tag

##AMQ SIDE (javascript)##
	-> find a way to store unique songIDs on sending that check type

find a way to populate finished checks every time you connect
  -> unique songid corrects don't come back on game hard reset / system change
  -> unique songIDs is a bit rough to lose because it's across all quizzes
[NEW EXPLOIT] changing AMQ settings after a quiz has been loaded can load normal settings and cheese checks
backspace doesn't work again
chat icons [wip]

show pending traps, or at least next in queue

attempt to reconnect on ap disconnect

traps that affect basic amq play
-> ui trap (a la unown trap)
-> no dd trap
-> pitch up trap
-> force lives
-> force autokey LOL
-> mute on answer
-> reverse audio

more useful Items
-> hint mode

*/

const {Client, itemsHandlingFlags} = await import(
    // Switched to a fork because main repo has a bug on hint ordering
    "https://unpkg.com/@airbreather/archipelago.js@2.0.5-airbreather"
    );

"use strict";

console.log("[AP] AMQ Archipelago client loaded");

//ToastLibary, for Announcements
const cssToast = document.createElement("link");
cssToast.href = "https://cdn.jsdelivr.net/npm/toastify-js/src/toastify.min.css";
cssToast.type = "text/css";
cssToast.rel = "stylesheet";
document.head.append(cssToast);

const scriptToast = document.createElement("script");
scriptToast.src = "https://cdn.jsdelivr.net/npm/toastify-js";
scriptToast.type = "text/javascript";
document.head.append(scriptToast);

// Input fields
const apMenuContainer = document.createElement("div");
apMenuContainer.id = "apMenu";

apMenuContainer.innerHTML = `
    <div id="apMenuArrow"> < </div>
    <form id="apConnectionForm">
        <fieldset id="apConnectionFields">
            <legend style="color:white">Connect to AP server</legend>
            <input name="hostname" placeholder="Address"/>
            <input name="port" placeholder="Port (38281 for local games)"/>
            <input name="slot" placeholder="Slot Name"/>
            <input name="password" placeholder="Password" type="password"/>
            <button id="apConnectSubmit" style="color:#555555" type="submit">Connect</button>
            <br/>
            <span id="apFormError" class="APhide"></span>
        </fieldset>
    </form>
    <form id="apHintForm">
        <fieldset id="apHintFields" disabled>
            <input name="item" placeholder="Item name" list="itemList">
            <datalist id="itemList">/* populated after connection */</datalist>
            <input style="color:#555555" type="submit" value="Hint this!">
        </fieldset>
    </form>
`;


const formStyle = `
    #apMenu {
        margin: 0;
        padding: 15px;
        position: absolute;
        top: 30%;
        left: 0;
        z-index: 99999;
        display: flex;
        justify-content: center;
        align-items: center;
        flex-wrap: wrap;
        gap: 1rem;
        width: 20%;
        background-color: #1B1B1B;
        box-sizing: content-box;
        transition: 0.5s;

        &.isClosed {
          left: -21.5%;
        }
    }
    #apFormError {
        color: red;
        font-weight: bold;
    }
    #apMenuArrow {
        position: absolute;
        right: -20px;
        background-color: #1B1B1B;
        padding: 10px;
        border-radius: 10px;
    }
    #apConnectionForm {
        color: #555555;
    }
    #apConnectionFields:disabled {
        color: white;
    }
    #apHintForm {
        color: #515151
    }
    #apHintForm:disabled {
        color: white;
    }
`;

const consoleInput = document.createElement("input")
consoleInput.id = "apCommandInput"
consoleInput.placeholder = "!command"
consoleInput.disabled = true;

// Console
consoleInput.addEventListener("keydown", function (event) {
	if (event.key === "Enter") {
        event.preventDefault();
        window.client.messages.say(consoleInput.value);
        consoleInput.value = "";
    }
});
apMenuContainer.append(consoleInput);

// Settings panel
let apClientSettings = { // init for code completion <3
    hideHints: '',
    hideConnection: '',
    hideOtherItems: '',
}
apClientSettings = JSON.parse(localStorage.apClientSettings || "{}");
let onApClientSettingUpdate = setting => {
};

const settingsPanel = document.createElement("div");
settingsPanel.id = "apSettingsPanel";

settingsPanel.innerHTML = `
<details><summary >AP client settings</summary>
    <fieldset><legend style="color:white">Notification filters</legend>
        <label><input type="checkbox" name="hideHints" ${apClientSettings.hideHints ? "checked" : ""} />Hide hints</label>
        <label><input type="checkbox" name="hideConnection" ${apClientSettings.hideConnection ? "checked" : ""} />Hide players joining and leaving</label>
        <label><input type="checkbox" name="hideOtherItems" ${apClientSettings.hideOtherItems ? "checked" : ""} />Hide checks for other games</label>
    </fieldset>
    <br/>
    <button id="apDanger">RESET SAVE</button>
</details>
`

const settingsStyle = `
    #apSettingsPanel {
        & label {
          display: block;
        }
        & summary {
          margin-bottom: 10px;
        }
    }
    #apDanger {
        background-color: #D32F2F;
        color: white;
    }
`;

settingsPanel.querySelectorAll('input').forEach(input => input.addEventListener("change", e => {
    apClientSettings[e.target.name] = e.target.checked;
    onApClientSettingUpdate(e.target.name)
    localStorage.apClientSettings = JSON.stringify(apClientSettings);
}));

apMenuContainer.append(settingsPanel);

document.body.prepend(apMenuContainer);

// Injecting AP client style
const style = document.createElement("style");
style.textContent = `
    .hinted { opacity: 1 !important }
    .APhide { display: none !important }
` + formStyle + settingsStyle;
document.head.append(style);

function typeToText(element) {
    const id = Number(element.text);

    if (element.type === "player_id" && !isNaN(id)) {
        return window.client.players.findPlayer(parseInt(element.text, 10))?.alias;
    } else if (element.type === "item_id" && !isNaN(id)) {
        return window.client.package.lookupItemName(
            window.client.players.findPlayer(element.player)?.game ?? "",
            parseInt(element.text, 10),
        );
    } else if (element.type === "location_id" && !isNaN(id)) {
        return window.client.package.lookupLocationName(
            window.client.players.findPlayer(element.player)?.game ?? "",
            parseInt(element.text, 10),
        );
    } else if (element.text !== undefined) {
        return element.text;
    } else {
        return element;
    }
}

function packetToText(packet) {
    if (packet === undefined) {
        return "";
    }
    let msg = "";
    packet.forEach((element) => {
        msg += typeToText(element);
    });
    return msg;
}

function sendCheckIdToAp(id) {
	console.log(`[AP] Sending Check ID ${id} to Archipelago`);
    window.client.check(id);
}

function connectAP(e) {
    e.preventDefault();
    console.debug("CONNECTION ATTEMPT", e);
    window.client = new Client();

    const fields = document.getElementById("apConnectionFields");
    const apFormError = document.getElementById("apFormError");
    fields.disabled = true;
    apFormError.classList.add("APhide");

    const handleError = error => {
        console.error("Error during connection attempt: ", error.toString())
        document.getElementById("apConnectionFields").disabled = true;
        apFormError.textContent = error.toString();
        apFormError.classList.remove("APhide");
        fields.disabled = false;
    };

    const {hostname, port, slot, password} = e.target;
    if (!hostname.value || !port.value || !slot.value) {
        handleError("Address, Port and Slot Name should not be empty!");
        return;
    }

    if (parseInt(port.value) !== parseInt(localStorage.getItem("port"))) {
        if (
            confirm(
                "Your Port changed, so this might be a new Game. DELETE LOCAL SAVE GAME?\nCancel to load your save normally.",
            ) === true
        ) {
            resetAP();
        }
    }

    let self = this;
    const connectionInfo = {
        password: password.value,
        items_handling: itemsHandlingFlags.all,
    };
    const url = hostname.value + ":" + port.value;

    // If connected
    window.client.socket.disconnect();

    // Set up event listeners
    window.client.socket.on("connected", async (packet) => {
        console.log("Connected to server: ", packet);
        await appendFunctions(packet);
        save();
    });

    //TODO: change this to DataPackageManager because !collect sucks
    //--> can just send highScore array and correctList array via set and run a setnotify at the start to keep them updated
    window.client.socket.on("roomUpdate", (packet) => {
        console.log("Room update: ", packet);
		
		// Update High Scores using checked_locations
		if (packet?.checked_locations) {
			console.log(`[AP] Updating Checked locations`);
			for (let check of packet.checked_locations.sort()) {
				//SongSanity

				// High Scores per quiz
				if (OFFSET.LOCATIONS.isHighScore(check)) {
					let quizIndex = Math.floor((check - OFFSET.LOCATIONS.QUIZ) / 100000);
					console.log(`[AP] Adjusting Quiz ${quizIndex} High Score: `, check);
					highScore[quizIndex] = check - (quizIndex*100000) - OFFSET.LOCATIONS.QUIZ;
					
					// Grant Quiz Clear if necessary
					if (highScore[quizIndex] >= Math.ceil(gameOptions.quiz_counts[quizIndex] * gameOptions.quiz_goal / 100) && !clearItems?.includes[quizIndex]) {
						console.log(`[AP] Quiz ${quizIndex} cleared!`);
						clearItems.push(quizIndex);
					}
				}

				// Final Quiz High scores
				if (OFFSET.LOCATIONS.isFinalQuizScore(check)) {
					console.log(`[AP] Adjusting Final Quiz High Score: `, check);
					highScore[0] = check - OFFSET.LOCATIONS.FINAL;
				}
			}
		}
    });

    window.client.socket.on("receivedItems", async (packet) => {
        while (!gameAPReady) {
            console.debug("Game data not ready... delaying item receiving");
            await new Promise(res => setTimeout(res, 100));
        }
        console.log("Received Items: ", packet);

        // When items.length > 1 it's a reconnect
        if (packet.items.length > 1) {
            const difference = [];

            const receiveNewItem = networkItem => {
                receiveItem(networkItem.item, true);
                difference.push(networkItem.item);
            }

            const receivedItemsById = Object.groupBy(receivedItems || [], x => x);
            const networkItemsById = Object.groupBy(packet.items, x => x.item);
            for (let id in networkItemsById) {
                if (!receivedItemsById[id]) {
                    // New item
                    networkItemsById[id].forEach(i => receiveNewItem(i, true));
                } else if (receivedItemsById[id].length < networkItemsById[id].length) {
                    // Further occurrences of fillers, progressive... any item that can appear multiple times.
                    // FIXME regression: fillers obtained while away are not skipped anymore
                    const missing = networkItemsById[id].length - receivedItemsById[id].length;
                    for (let i = 0; i < receivedItemsById[id].length; i++) receiveItem(id, false);
                    for (let i = 0; i < missing; i++) receiveNewItem(networkItemsById[id][0]);
                } else {
                    networkItemsById[id].forEach(i => receiveItem(id, false));
                }
            }
            // Compare serverItems with local saved (and executed Items)
            console.log("serverItems", packet.items.map(x => x.item));
            console.log("receivedItems", receivedItems);
            console.log("difference", difference);
        } else {
            // Just one Item means its new > always use
            receiveItem(packet.items[0].item, true);
        }
    });

    window.client.socket.on("locationInfo", (packet) => {
        console.log("Hint: ", packet);
        self.hints.concat(packet.items);
    });

    window.client.socket.on("printJSON", (packet) => {
        console.debug("Print JSON: ", packet);
        let msg = packetToText(packet.data);
        if (msg === "") {
            return;
        }
        console.log("MSG: " + msg);
        toast(msg, packet);
    });

    window.client.socket.on("disconnected", async (packet) => {
        console.log("Disconnected from server: ", packet);
        messageDisplayer.displayMessage(
                                "Disconnected from AP",
                                "Please reconnect to the server and re-load AP Quiz before proceeding."
                            );
        sendGlobalChatMessage("Disconnected from AP, please reconnect to the server and re-load AP Quiz before proceeding.");
        // Reset AP Client window fields for reconnect
		fields.disabled = false;
        consoleInput.disabled = true;
        document.getElementById("apHintFields").disabled = true;
    });

    // Connect to the Archipelago server
    window.client
        .login(url, slot.value, gameName, connectionInfo)
        .then(() => {
            console.log("Connected to the server");

			// Populates AP Client Hint Field with itemList
            document.getElementById("apHintFields").disabled = false;
            consoleInput.disabled = false;
			const itemList = document.getElementById("itemList");
            Object.keys(window.client.package.findPackage(gameName).itemTable).forEach(item => itemList.innerHTML += `<option value="${item}">`);
        })
        .catch(handleError);

    // Disconnect from the server when unloading window
    window.addEventListener("beforeunload", () => {
        window.client.socket.disconnect();
    });
}

const hintItem = e => {
    e.preventDefault();
    window.client.messages.say("!hint " + e.target.item.value)
        .then(() => e.target.item.value = "");
}

const toggleMenu = () => {
    apMenuContainer.classList.toggle("isClosed");
    document.getElementById("apMenuArrow").textContent = apMenuContainer.classList.contains("isClosed") ? ">" : "<";
}

document.getElementById("apConnectionForm").addEventListener("submit", connectAP);
document.getElementById("apHintForm").addEventListener("submit", hintItem);
document.getElementById("apMenuArrow").addEventListener("click", toggleMenu);
document.getElementById("apDanger").addEventListener("click", resetAP);


/////////////////
//GAME SETTINGS//
/////////////////


// AP -> AMQ variables
const gameName = "Anime Music Quiz";
let gameAPReady = false;
let receivedItems = [];
let songList = []; // playable songList based on progressive items, 0 final, 1+ indiv. quizzes

// Check-sending variables
let correctList = []; // unique songids for songsanity
let correctCount = []; // only current quiz attempt
let highScore = []; // 0 final, 1-50 indiv. quizzes, 51+ genre/tag quizzes
let currentList = [];
let currentIndex = 0;

// Misc constants
let queuedTraps = [];
let finalQuizEnabled = "Locked";
let clearItems = [];
let selectedCustomQuizName = null; // reconnect variable, prevents some cheese

// Fields should be the same as Options.py
const gameOptions = {
    quiz_counts: {}, // Quiz names + counts
    quiz_types: [], // Quiz names list
	quiz_song_list: [], // Master list to populate songList
    progressive_quizzes: false,
    progressive_songs: false,
    quiz_goal: 70, // For quiz clear updates
    final_quiz_unlock: 0, // For final quiz unlock update
    guess_time: 20,
};

// FIXME: form fields should be stored in a APGame object or something but too much refacto for one commit. quick compat fix and will do at later time
const {hostname, port, slot: name, password} = document.getElementById("apConnectionForm");

// TODO: probably put setreply here?
function save() {
    console.log("Saving...");
    localStorage.setItem("receivedItems", JSON.stringify(receivedItems));
    localStorage.setItem("songList", JSON.stringify(songList));
    localStorage.setItem("correctList", JSON.stringify(correctList));
    localStorage.setItem("queuedTraps", JSON.stringify(queuedTraps));
    localStorage.setItem("host", hostname.value);
    localStorage.setItem("port", port.value);

    //Reconnect values
    localStorage.setItem("correctCount", JSON.stringify(correctCount));
    localStorage.setItem("currentList", JSON.stringify(currentList));
    localStorage.setItem("currentIndex", currentIndex);

    //AP client values
    if (port.value === "") localStorage.setItem("port", "38281"); //Handle blank port -> default port
    localStorage.setItem("name", name.value);
    localStorage.setItem("password", password.value);
}

// TODO: will only need to load receivedItems and queuedTraps so that traps aren't always received for the first time
function load() {
    console.log("Loading...");
    receivedItems = JSON.parse(localStorage.getItem("receivedItems")) || [];
    songList = JSON.parse(localStorage.getItem("songList")) || [];
    correctList = JSON.parse(localStorage.getItem("correctList")) || [];
    queuedTraps = JSON.parse(localStorage.getItem("queuedTraps")) || [];

    console.log(
		"Received Items: ", receivedItems,
		"Song List: ", songList,
		"High Score: ", highScore,
		"Correct List: ", correctList,
		"Queued Traps: ", queuedTraps
	);

    //Reconnect values
    correctCount = JSON.parse(localStorage.getItem("correctCount")) || [];
    currentList = JSON.parse(localStorage.getItem("currentList")) || [];
    currentIndex = localStorage.getItem("currentIndex") || 0;

    console.log(
        "correctCount: ", correctCount,
        "currentList: ", currentList,
        "currentIndex: ", currentIndex,
    );

    let urlParams = new URLSearchParams(window.location.search);
    hostname.value =
        urlParams.get("host") ||
        urlParams.get("Host") ||
        localStorage.getItem("host") ||
        hostname.value ||
        "archipelago.gg";
    port.value =
        urlParams.get("port") ||
        urlParams.get("Port") ||
        localStorage.getItem("port") ||
        port.value ||
        "";
    name.value =
        urlParams.get("name") ||
        urlParams.get("Name") ||
        localStorage.getItem("name") ||
        name.value ||
        "";
    password.value =
        urlParams.get("password") ||
        urlParams.get("Password") ||
        localStorage.getItem("password") ||
        password.value ||
        "";
}

// TODO: will only need to reset receivedItems and queuedTraps because of load() changes
function resetAP(e) {
    if (!confirm("This will reset your AMQ local save data. You will lose your unique song IDs list for song sanity checks and any previously-received traps will be re-sent. Continue?")) {
        e.preventDefault();
    } else {
        console.log("[AP] Deleting local save data.");
        receivedItems = [];
        songList = [];
        highScore = [];
        correctList = [];
		clearItems = [];
        queuedTraps = [];
		finalQuizEnabled = "Locked";
        localStorage.setItem("songList", "[]");
        localStorage.setItem("correctList", "[]");
        localStorage.setItem('receivedItems', "[]");
        localStorage.setItem('queuedTraps', "[]");
    }
}

load();

// TODO: figure out if we keep toast for notifications, maybe just for connection successful
// 		-> maybe a toggle in the client settings?
function toast(message, {receiving, item, type} = {}) {

    if (type === "error") {
        sendSystemMessage("⚠️ " && `${message}`);
        //Game.APNotify("Error", message, [1, 7]); // "!" icon
        return;
    }

    const me = window.client.players.self;

    if (receiving === me.slot) {
        if (type === "ItemSend") {
            const sender = window.client.players.findPlayer(item.player);
            const senderName = sender.slot === window.client.players.self.slot ? "You" : sender.alias;
            const locationName = window.client.package.lookupLocationName(sender.game, item.location);

            let id;
            let name = window.client.package.lookupItemName(gameName, item.item);
            let icon;

            //Game.Notify("Item received", `<span class="itemSend">${senderName} just found your <b>${name}</b> at ${locationName} !</span>`, icon);
            //sendSystemMessage(`[Item]: ${senderName} just found your ${name} at ${locationName}`);
            //OFFSET.ITEMS.isUpgrade(item.item) && Game.NotifyTooltip("function(){return Game.crateTooltip(Game.UpgradesById[" + id + "]);}");
            //OFFSET.ITEMS.isUpgrade(item.item);
			Toastify({
				text: `[Item]: ${senderName} just found your ${name} at ${locationName}`,
				duration: 5000
			}).showToast();
            window.client.return;
        }
    }
    if (type === "Hint") {
        const receiver = window.client.players.findPlayer(receiving);
        const sender = window.client.players.findPlayer(item.player);
        const itemName = window.client.package.lookupItemName(receiver.game, item.item);
        const locationName = window.client.package.lookupLocationName(sender.game, item.location);

        if (apClientSettings.hideHints) {
            console.debug("Skipped hint notification (user settings)");
            return;
        }

        //Game.APNotify("Hint", `${receiver.alias}'s <b>${itemName}</b> is located at <b>${locationName}</b> in ${sender.alias}'s world</div>`, icon);
        sendGlobalChatMessage("[Hint]: " && `${receiver.alias}'s <b>${itemName}</b> is located at <b>${locationName}</b> in ${sender.alias}'s world</div>`);
        item.player === window.client.players.self.slot
        //&& Game.APNotifyTooltip('function(){return Game.crateTooltip(Game.AchievementsById['+(item.location-OFFSET.ACHIEVEMENTS)+']);}');
        return;
    }

    if (apClientSettings.hideOtherItems && type === "ItemSend" && item.player !== me.slot) {
        console.debug("Skipped check notification (user settings)");
        return;
    }
    if (apClientSettings.hideConnection && (type === "Join" || type === "Part")) {
        console.debug("Skipped join/leave notification (user settings)");
        return;
    }

    //Game.APNotify("Archipelago", message);
    sendGlobalChatMessage(message);
    //if (type === "ItemSend" && item.player === me.slot) Game.APNotifyTooltip("function(){return Game.crateTooltip(Game.AchievementsById[" + (item.location - OFFSET.ACHIEVEMENTS) + "]);}");

	//trialing this toastify thing
    Toastify({
        text: message,
        duration: 5000
      }).showToast();
}

const OFFSET = {
    ITEMS: {
		QUIZ: 100,
        FILLERS: 70000000,
        TRAPS: 80000000,
		VICTORY: 90000000,
		isQuizUnlock: id => Math.floor(id / 100) * 100 === OFFSET.ITEMS.QUIZ,
        isFiller: id => Math.floor(id / 10000000) * 10000000 === OFFSET.ITEMS.FILLERS,
        isTrap: id => Math.floor(id / 10000000) * 10000000 === OFFSET.ITEMS.TRAPS,
        isVictory: id => Math.floor(id / 10000000) * 10000000 === OFFSET.ITEMS.VICTORY, //needed once multiple wincons are added
    },
	LOCATIONS: { //multiplied by currentIndex
		SONG: 10000000,
		QUIZ: 20000000, //euh i finally learned how this works, adding 100000 per quiz index
		FINAL: 60000000,
		isHighScore: id => Math.floor(id / 10000000) * 10000000 === OFFSET.LOCATIONS.QUIZ,
		isFinalQuizScore: id => Math.floor(id / 10000000) * 10000000 === OFFSET.LOCATIONS.FINAL,
	}
}

function receiveItem(item, firstTime) {
    let itemId = parseInt(item);

    if (firstTime) {
        receivedItems.push(itemId);
        console.log(`I apply a new item! ${itemId}`);
        if (OFFSET.ITEMS.isFiller(itemId)) {
            switch (itemId) {
                case OFFSET.ITEMS.FILLERS + 1 :
                    console.log("[AP] Receiving 100 Notes Filler:", itemId);
                    break;
				case OFFSET.ITEMS.FILLERS + 2 :
                    console.log("[AP] Receiving Trap Amnesty:", itemId);
					trapAmnesty = true;
                    break;
				case OFFSET.ITEMS.FILLERS + 3 :
                    console.log("[AP] Receiving 100 EXP Filler:", itemId);
                    break;
            }
        } else if (OFFSET.ITEMS.isTrap(itemId)) {
			queuedTraps.push(itemId);
            switch (itemId) {
                case OFFSET.ITEMS.TRAPS + 1 :
                    console.log("[AP] Receiving Double Speed Trap:", itemId);
                    break;
                case OFFSET.ITEMS.TRAPS + 2 :
                    console.log("[AP] Receiving VuhrCulls's Trap - UGANDA MUSIC QUIZ:", itemId);
                    break;
                case OFFSET.ITEMS.TRAPS + 3 :
                    console.log("[AP] Receiving FeyFey's Trap - Idols WOOOO:", itemId);
                    break;
                case OFFSET.ITEMS.TRAPS + 4 :
                    console.log("[AP] Receiving FeyFey's Trap - VN Artists:", itemId);
                    break;
				case OFFSET.ITEMS.TRAPS + 5 :
					console.log("[AP] Receiving 2+8s End Sample Trap:", itemId);
                    break;
				case OFFSET.ITEMS.TRAPS + 6 :
					console.log("[AP] Receiving Sewim's Trap - ORG:", itemId);
                    break;
                case OFFSET.ITEMS.TRAPS + 7 :
                    console.log("[AP] Receiving Alice's Trap - Random Chanting", itemId);
                    break;
				case OFFSET.ITEMS.TRAPS + 8 :
                    console.log("[AP] Receiving Wyatt's Trap - Random 0-10 Diff", itemId);
                    break;
				case OFFSET.ITEMS.TRAPS + 9 :
                    console.log("[AP] Receiving Flato's Trap - Random OP 2020+", itemId);
                    break;
				case OFFSET.ITEMS.TRAPS + 10 :
                    console.log("[AP] Receiving VuhrCulls's Trap - Fake Tour Ping", itemId);
					messageDisplayer.displayMessage(
						"Fake Tour Ping Received",
						"Check Tour Server Discord"
					);
                    break;
				case OFFSET.ITEMS.TRAPS + 11 :
					console.log("[AP] Receiving Lightning's Trap - Sora Amamiya Solos + TrySail + TRINITYAiLE", itemId);
					break;
				case OFFSET.ITEMS.TRAPS + 12 :
					console.log("[AP] Receiving paperyoshi10's Trap - China HaHa", itemId);
					break;
            }
        } else if (itemId === OFFSET.ITEMS.VICTORY) {
				console.log("[AP] Receiving Victory Item:", itemId);
				sendCheckIdToAp(itemId);
				messageDisplayer.displayMessage(
					`${name.value} goaled!`,
					"Thanks for hosting"
				);
				window.client.goal();
			} else if (OFFSET.ITEMS.isQuizUnlock(itemId)) {
            console.log("[AP] Receiving Quiz Unlock", itemId);
            if (!gameOptions.progressive_songs) {
                gameOptions.quiz_song_list[itemId - OFFSET.ITEMS.QUIZ - 1].forEach(function(songId) {
                    if (!songList[0]?.includes(songId)) {
                        (songList[0] ??= []).push(songId);
                    }
                });
            }
        } else {
			console.log(`[AP] Receiving Progressive Song Unlock (Quiz ${itemId})`);

			//Update progressive item counts
			let counts = {};
			for (let num of receivedItems) {
				counts[num] = counts[num] ? counts[num] + 1 : 1;
			}

			let songId = gameOptions.quiz_song_list[itemId - 1][counts[itemId] - 1];
			if (songId) {
                if (!songList[itemId]?.includes(songId)) {
				    (songList[itemId] ??= []).push(songId);
			    }
                if (!songList[0]?.includes(songId)) {
                    (songList[0] ??= []).push(songId);
			    }
            }
        }
    }
    save();
}

async function appendFunctions(packet) {

    // Read all game options
    await window.client.players.self.fetchSlotData().then((slotData) => {
        console.log(slotData);

		// Populate gameOptions
        Object.keys(gameOptions).forEach(optionName => gameOptions[optionName] = slotData[optionName]);
        console.log("Game options:", gameOptions);

        //Update gameOptions.quiz_types with any randomized quizzes
        gameOptions.quiz_types = Object.keys(gameOptions.quiz_counts);

        //Populate entire songList if Progressive Songs are turned off
        if (!gameOptions.progressive_songs) {
            gameOptions.quiz_song_list.forEach (function(songs, index) {
                songList[index + 1] = songs;
				if (!gameOptions.progressive_quizzes) {
					for (let songId of songs) {
						if (!songList[0]?.includes(songId)) {
							(songList[0] ??= []).push(songId);
						}
					}
				}
            });
        }
		
		// Update High Scores using checked_locations from connection packet
		for (let check of packet.checked_locations.sort()) {
			//SongSanity WIP

			// High Scores per quiz
			if (OFFSET.LOCATIONS.isHighScore(check)) {
				let quizIndex = Math.floor((check - OFFSET.LOCATIONS.QUIZ) / 100000);
				console.log(`[AP] Adjusting Quiz ${quizIndex} High Score: `, check);
				highScore[quizIndex] = check - (quizIndex*100000) - OFFSET.LOCATIONS.QUIZ;
			}

			// Final Quiz High scores
			if (OFFSET.LOCATIONS.isFinalQuizScore(check)) {
				console.log(`[AP] Adjusting Final Quiz High Score: `, check);
				highScore[0] = check - OFFSET.LOCATIONS.FINAL;
			}
		}
		console.log("[AP] High Scores Updated: ", highScore);
		
		//Populate quiz clear items
		Object.values(gameOptions.quiz_counts).forEach (function(count, index) {
			if (highScore[index + 1] >= Math.ceil(count * gameOptions.quiz_goal / 100)) {
				clearItems.push(index + 1);
			}
		});
		console.log(`[AP] Clear Items Updated: `, clearItems);

        //Unlock Combined Quiz if FinalQuizUnlock = 0
        if (gameOptions.final_quiz_unlock === 0) {
            finalQuizEnabled = "Unlocked";
			console.log(`[AP] Final Quiz Auto-unlocked`);
        }
    });

    gameAPReady = true;
    console.log("[AP] gameAPReady: ", gameAPReady);
    setup();
}

//////////////////////////////
// AMQ ARCHIPELAGO SETTINGS //
//////////////////////////////

// Disable in a Jam, Ranked, or Themed Quiz Lobby
function shouldDisableScript() {
	
    if (typeof lobby !== 'undefined' && lobby.inLobby && lobby.settings) {
        const gameMode = lobby.settings.gameMode;
        if (gameMode === "Jam" || gameMode === "Ranked" || gameMode === "Themed") {
            return true;
        }
    }

    if (typeof quiz !== 'undefined' && quiz.inQuiz && quiz.gameMode) {
        const gameMode = quiz.gameMode;
        if (gameMode === "Jam" || gameMode === "Ranked" || gameMode === "Themed") {
            return true;
        }
    }

    return false;
}

let amqAPEnabled = false;

// Song Tracking during rounds
let currentSongNumber = 0;
let trapAmnesty = false;

// AMQ Community Quiz Flags
let isWaitingForQuizList = false;
let quizListAttempts = 0;
let pendingQuizData = null;

// AP Quiz Loading Flags
let quizLoaded = false;

function setup() {
    console.log("[AP] Starting setup...");

    createUI();
    setupListeners();
    hijackStartButton();

    console.log("[AP] Setup complete!");
}

function hijackStartButton() {
    console.log("[AP] Setting up start button click prevention...");

    // Use MutationObserver to watch for start button appearance/changes
    const startButtonObserver = new MutationObserver(() => {
        const startButton = $("#lbStartButton");
        if (startButton.length === 0) return;

        // Remove any existing handlers to avoid duplicates
        startButton.off("click.amqAP");

        // Attach click handler
        startButton.on("click.amqAP", function (e) {
            const buttonText = startButton.find("h1").text().trim();

            // Only check for "Start" button, not "Ready" or other states
            if (buttonText !== "Start") {
                return; // Let normal behavior proceed
            }

            // Disable script in restricted modes (Jam, Ranked, Themed)
            if (shouldDisableScript()) {
                console.log("[AP] Script disabled: Jam, Ranked, or Themed mode detected");
                return; // Let normal behavior proceed
            }

            // Check if AP is enabled and quiz needs to be fetched
            if (amqAPEnabled) {
                console.log("[AP] Start button clicked, AP enabled, checking AP quiz status...");

                if (selectedCustomQuizName && selectedCustomQuizName.startsWith("AP ")) {
                    if (!quizLoaded) {
                        console.log("[AP] AP Quiz not loaded yet, preventing start.");
                        e.preventDefault();
                        e.stopPropagation();
                        e.stopImmediatePropagation();

                        messageDisplayer.displayMessage(
                            "AP Quiz Not Ready",
                            "Please wait for your selected AP quiz to load before starting"
                        );
                        return false;
                    } else {
						// Quiz is ready, allow normal start
                        console.log("[AP] AP Quiz loaded, allowing start");
                    }
                } else {
					// If AP enabled but no AP Quiz selected, prevent starting to avoid cheesing checks
					console.log("[AP] No AP Quiz selected, preventing start.");
					e.preventDefault();
					e.stopPropagation();
					e.stopImmediatePropagation();

					messageDisplayer.displayMessage(
						"AP Quiz Not Selected",
						"Please load an AP quiz or disable AMQArchipelago to continue."
					);
					return false;
				}
            } // If AMQ AP not enabled, allow normal start
        });
    });

    // Observe the lobby page for start button
    const lobbyContainer = $("#lobbyPage");
    if (lobbyContainer.length > 0) {
        startButtonObserver.observe(lobbyContainer[0], {
            childList: true,
            subtree: true
        });
    }

    // Also check immediately in case button already exists
    setTimeout(() => {
        const startButton = $("#lbStartButton");
        if (startButton.length > 0) {
            startButton.off("click.amqAP");
            startButton.on("click.amqAP", function (e) {
                const buttonText = startButton.find("h1").text().trim();

                if (buttonText !== "Start") {
                    return;
                }

                // Disable script in restricted modes (Jam, Ranked, Themed)
                if (shouldDisableScript()) {
                    console.log("[AP] Script disabled: Jam, Ranked, or Themed mode detected");
                    return; // Let normal behavior proceed
                }

                if (amqAPEnabled) {
                    console.log("[AP] Start button clicked, AP enabled, checking AP Quiz status...");

                    if (selectedCustomQuizName && selectedCustomQuizName.startsWith("AP ")) {
                        if (!quizLoaded) {
                            console.log("[AP] Quiz not loaded yet, preventing start.");
                            e.preventDefault();
                            e.stopPropagation();
                            e.stopImmediatePropagation();

                            messageDisplayer.displayMessage(
                                "Quiz Not Ready",
								"Please wait for your selected AP quiz to load before starting"
                            );
                            return false;
                        } else {
							console.log("[AP] AP Quiz loaded, allowing start");
                        }
                    } else {
						// If AP enabled but no AP Quiz selected, prevent starting to avoid cheesing checks
						console.log("[AP] No AP Quiz selected, preventing start.");
						e.preventDefault();
						e.stopPropagation();
						e.stopImmediatePropagation();

						messageDisplayer.displayMessage(
							"AP Quiz Not Selected",
							"Please load an AP quiz or disable AMQArchipelago to continue."
						);
						return false;
					}
                }
            });
        }
    }, 500);

    console.log("[AP] Start button click prevention setup complete");
}

function generateCommand() {
    let dataTemplate = `{"command":{"command":"save quiz","type":"quizCreator","data":{"quizSave":{"name":"AP Quiz","description":"yay","tags":[],"ruleBlocks":[{"randomOrder":false,"songCount":100,"guessTime":{"guessTime":20,"extraGuessTime":0},"samplePoint":{"samplePoint":[0,100]},"playBackSpeed":{"playBackSpeed":1},"blocks":[{"connectUp":false,"annSongId":22042}],"duplicates":true,"guessModes":{"song":true,"tinyVideo":false,"blurVideo":false}}],"ruleBlockRandomOrder":true},"quizId":null}}}`;

    console.log(`[AP] Generating Quiz ${currentIndex}`);
    const data = JSON.parse(dataTemplate);
	let quizBlock = data.command.data.quizSave.ruleBlocks[0];

    let songListNew = [];
    shuffle(songList[currentIndex] ??= []);
	for (let songId of songList[currentIndex]) {
		songListNew.push({
			connectUp: false,
			locked: false,
			annSongId: songId
		});
    }

    if (songListNew === 0) {
		// This might not happen ever
        console.error("[AP] Quiz has 0 songs, cannot save");
        sendSystemMessage("Cannot select quiz: The quiz has 0 songs unlocked. Please select another quiz.");
        return;
    }

    data.command.data.quizSave.name = `AP Quiz ${currentIndex || "Final"} [${highScore[currentIndex] || 0} / ${songList[currentIndex]?.length || 0}]`
    quizBlock.songCount = songListNew.length;
    data.command.data.quizSave.description = `${name.value} (${port.value})`;
    quizBlock.guessTime.guessTime = gameOptions.guess_time;

    // Apply first trap of queuedTraps to songList
    let songListIndex = [];
    let trapBlocked = false;
    if (queuedTraps[0]) {
        shuffle(queuedTraps);
        console.log(`[AP] Applying Trap ${queuedTraps[0]}`);
        let trapList = [];
        let trapBlock = {};
		//TODO: make an algorithmBlock template, and edit it in the trap cases so it only appears once
        let algorithmBlock = {};
		for (let i = 0; i < 10; i++) {
			songListIndex.push(Math.floor(Math.random() * songListNew.length));
		}
        switch (queuedTraps[0]) {
            case OFFSET.ITEMS.TRAPS + 1 : // generic double speed
				sendGlobalChatMessage("⚠️ Double Speed Trap applied");
				for (let index of songListIndex) {
                    let trapSong = {
                        connectUp: false,
                        locked: false,
                        annSongId: songListNew[index].annSongId,
                        playBackSpeed: {playBackSpeed: 2}
                    };
					songListNew[index] = trapSong;
				}
                break;
            case OFFSET.ITEMS.TRAPS + 2 : // vuhr trap uganda
				sendGlobalChatMessage("⚠️ UGANDA MUSIC QUIZ Trap applied (by: VuhrCulls)");
				trapList = [
					[43186, 24],
					[14098, 22],
					[44810, 23],
					[12367, 22],
					[14188, 57],
					[24691, 45],
					[11773, 11],
					[16603, 47],
					[10381, 0],
					[45175, 19],
					[25676, 67],
					[24033, 56],
					[15893, 52],
					[16490, 0],
					[28711, 56],
					[10854, 56],
					[20298, 52],
					[9738, 12],
					[32243, 50],
					[16102, 28],
					[16774, 67],
					[35213, 11],
					[38971, 22],
					[18952, 13],
					[35325, 14],
					[12077, 23],
					[29842, 37],
					[10271, 45],
					[32561, 23],
					[18943, 69],
					[1706, 68],
					[34905, 59],
					[4162, 58],
					[834, 66],
					[9384, 100],
					[7752, 61],
					[43189, 28],
					[27837, 78],
					[6635, 33],
					[46419, 11],
				];
				for (let index of songListIndex) {
					let trapIndex = Math.floor(Math.random() * trapList.length);
					songListNew[index] = {
						connectUp: false,
						locked: false,
						annSongId: trapList[trapIndex][0],
						samplePoint: {samplePoint: trapList[trapIndex][1]}
					};
					trapList.splice(trapIndex, 1);
				}
                break;
            case OFFSET.ITEMS.TRAPS + 3 : // fey trap 1 idols
				sendGlobalChatMessage("⚠️ IDOLS WOOOO Trap applied (by: FeyFey)");
				trapList = [12612, 14069, 7490, 12308, 17902, 34476, 36587, 8637, 11473, 14206, 40383, 42812, 15213, 43228, 11452, 13052];
				shuffle(trapList);
				for (let index of songListIndex) {
					songListNew[index] = {
						connectUp: false,
						locked: false,
						annSongId: trapList.pop()
					};
				}
                break;
            case OFFSET.ITEMS.TRAPS + 4 : // fey trap 2 vn
				sendGlobalChatMessage("⚠️ VN Artists Trap applied (by: FeyFey)");
				trapList = [8967, 20901, 5422, 10941, 6226, 7166, 7282, 27882, 6341, 6342, 7889, 8553, 2195, 2453, 7810, 8885];
				shuffle(trapList);
				for (let index of songListIndex) {
					let trapIndex = Math.floor(Math.random() * trapList.length);
					songListNew[index] = {
						connectUp: false,
						locked: false,
						annSongId: trapList.pop()
					};
				}
                break;
			case OFFSET.ITEMS.TRAPS + 5 : // generic 2+8s end sample
				sendGlobalChatMessage("⚠️ 2+8s End Sample Trap applied");
                for (let index of songListIndex) {
                    let trapSong = {
                        connectUp: false,
                        locked: false,
                        annSongId: songListNew[index].annSongId,
                        samplePoint: {samplePoint: 100},
                        guessTime: {
                            guessTime: 2,
                            extraGuessTime: 8
                        }
                    };
					songListNew[index] = trapSong;
				}
                break;
			case OFFSET.ITEMS.TRAPS + 6 : // sewim trap org
				sendGlobalChatMessage("⚠️ ORG Trap applied (by: Sewim)");
                for (let index of songListIndex) {
                    let trapSong = {
                        connectUp: false,
                        locked: false,
                        annSongId: songListNew[index].annSongId,
                        guessTime: {
                            guessTime: 1,
                            extraGuessTime: 15
                        }
                    };
					songListNew[index] = trapSong;
				}
                break;
            case OFFSET.ITEMS.TRAPS + 7 : //alice trap random chanting
                sendGlobalChatMessage("⚠️ Random Chanting Trap applied (by: Alice)");
                // TODO: Disgustingly long Algorithm block
				algorithmBlock = {"locked":false,"settings":{"tags":[],"type":{"tv":true,"ona":true,"ova":true,"movie":true,"special":true},"genre":[],"vintage":{"standardValue":{"years":[1924,2026],"seasons":[0,3]},"advancedValueList":[]},"songType":{"advancedValue":{"random":10,"endings":0,"inserts":0,"openings":0},"standardValue":{"endings":true,"inserts":true,"openings":true}},"modifiers":{"dubSongs":true,"duplicates":true,"rebroadcastSongs":true},"animeScore":{"advancedOn":false,"advancedValue":[true,true,true,true,true,true,true,true,true],"standardValue":[2,10]},"playerScore":{"advancedOn":false,"advancedValue":[true,true,true,true,true,true,true,true,true,true],"standardValue":[1,10]},"numberOfSongs":10,"songSelection":{"advancedValue":{"random":10,"watched":0,"unwatched":0},"standardValue":1},"songPopularity":{"advancedOn":false,"advancedValue":[0,100],"standardValue":{"liked":true,"mixed":true,"disliked":true}},"animePopularity":{"advancedOn":false,"advancedValue":[1,9999],"standardValue":5},"songDifficulity":{"advancedOn":false,"advancedValue":[0,100],"standardValue":{"easy":true,"hard":true,"expert":true,"medium":true,"beginner":true}},"endingCategories":{"chanting":true,"standard":false,"character":false,"instrumental":false},"insertCategories":{"chanting":true,"standard":false,"character":false,"instrumental":false},"openingCategories":{"chanting":true,"standard":false,"character":false,"instrumental":false},"watchedDistribution":1},"connectUp":false};
				songListNew[songListIndex[0]] = algorithmBlock;
                trapBlocked = true;
                break;
			case OFFSET.ITEMS.TRAPS + 8 : //wyatt trap random 0-10
                sendGlobalChatMessage("⚠️ Random 0-10 Diff Trap applied (by: Wyatt)");
                // TODO: Disgustingly long Algorithm block
				algorithmBlock = {"locked":false,"settings":{"tags":[],"type":{"tv":true,"ona":true,"ova":true,"movie":true,"special":true},"genre":[],"vintage":{"standardValue":{"years":[1924,2026],"seasons":[0,3]},"advancedValueList":[]},"songType":{"advancedValue":{"random":10,"endings":0,"inserts":0,"openings":0},"standardValue":{"endings":true,"inserts":true,"openings":true}},"modifiers":{"dubSongs":true,"duplicates":true,"rebroadcastSongs":true},"animeScore":{"advancedOn":false,"advancedValue":[true,true,true,true,true,true,true,true,true],"standardValue":[2,10]},"playerScore":{"advancedOn":false,"advancedValue":[true,true,true,true,true,true,true,true,true,true],"standardValue":[1,10]},"numberOfSongs":10,"songSelection":{"advancedValue":{"random":10,"watched":0,"unwatched":0},"standardValue":1},"songPopularity":{"advancedOn":false,"advancedValue":[0,100],"standardValue":{"liked":true,"mixed":true,"disliked":true}},"animePopularity":{"advancedOn":false,"advancedValue":[1,9999],"standardValue":5},"songDifficulity":{"advancedOn":true,"advancedValue":[0,10],"standardValue":{"easy":true,"hard":true,"expert":true,"medium":true,"beginner":true}},"endingCategories":{"chanting":true,"standard":true,"character":true,"instrumental":true},"insertCategories":{"chanting":true,"standard":true,"character":true,"instrumental":true},"openingCategories":{"chanting":true,"standard":true,"character":true,"instrumental":true},"watchedDistribution":1},"connectUp":false};
				songListNew[songListIndex[0]] = algorithmBlock;
                trapBlocked = true;
                break;
			case OFFSET.ITEMS.TRAPS + 9 : //flato trap random op 2020+
                sendGlobalChatMessage("⚠️ Random OP 2020+ Trap applied (by: Flato)");
                // TODO: Disgustingly long Algorithm block
				algorithmBlock = {"locked":false,"settings":{"tags":[],"type":{"tv":true,"ona":true,"ova":true,"movie":true,"special":true},"genre":[],"vintage":{"standardValue":{"years":[2020,2026],"seasons":[0,3]},"advancedValueList":[]},"songType":{"advancedValue":{"random":0,"endings":0,"inserts":0,"openings":10},"standardValue":{"endings":false,"inserts":false,"openings":true}},"modifiers":{"dubSongs":true,"duplicates":true,"rebroadcastSongs":true},"animeScore":{"advancedOn":false,"advancedValue":[true,true,true,true,true,true,true,true,true],"standardValue":[2,10]},"playerScore":{"advancedOn":false,"advancedValue":[true,true,true,true,true,true,true,true,true,true],"standardValue":[1,10]},"numberOfSongs":10,"songSelection":{"advancedValue":{"random":10,"watched":0,"unwatched":0},"standardValue":1},"songPopularity":{"advancedOn":false,"advancedValue":[0,100],"standardValue":{"liked":true,"mixed":true,"disliked":true}},"animePopularity":{"advancedOn":false,"advancedValue":[1,9999],"standardValue":5},"songDifficulity":{"advancedOn":false,"advancedValue":[0,100],"standardValue":{"easy":true,"hard":true,"expert":true,"medium":true,"beginner":true}},"endingCategories":{"chanting":true,"standard":true,"character":true,"instrumental":true},"insertCategories":{"chanting":true,"standard":true,"character":true,"instrumental":true},"openingCategories":{"chanting":true,"standard":true,"character":true,"instrumental":true},"watchedDistribution":1},"connectUp":false};
				songListNew[songListIndex[0]] = algorithmBlock;
                trapBlocked = true;
                break;
			case OFFSET.ITEMS.TRAPS + 10 : //vuhr trap 2 fake tour ping
				trapBlock = {
					"time": 30,
					"delay": 0,
					"avatar": {
						"poseId": 6,
						"colorId": 660,
						"avatarId": 97,
						"characterId": 10
					},
					"locked": true,
					"message": `@Watched NGMC @Tour Addict @${name.value} VuhrCulls (@SakuraPianist) is hosting a NGMC Watched 0-40 with a twist™! Head over to #tour-information on the AMQTours server to sign up`,
					"connectUp": true,
					"videoDisplay": false
				};
				songListNew.splice(songListIndex[0], 0, trapBlock);
				break;
			case OFFSET.ITEMS.TRAPS + 11 : //lightning trap amamiya sora
				sendGlobalChatMessage("⚠️ Sora Amamiya Solos + TrySail + TRINITYAiLE Trap applied (by: Lightning)");
				trapList = [
					13694,
					14085,
					14088,
					14567,
					14748,
					14795,
					14941,
					15251,
					15428,
					15682,
					15906,
					16136,
					16244,
					17694,
					19245,
					20192,
					22522,
					26046,
					26308,
					27389,
					30746,
					31101,
					31439,
					31695,
					32531,
					32532,
					32611,
					33055,
					33352,
					33364,
					34597,
					35090,
					35091,
					35920,
					36343,
					37463,
					39813,
					40120,
					41237,
					42703,
					43306,
					44327,
					45452,
					46304,
					46711,
					48052,
					48705,
					49579,
				];
				shuffle(trapList);
				for (let index of songListIndex) {
					songListNew[index] = {
						connectUp: false,
						locked: false,
						annSongId: trapList.pop()
					};
				}
                break;
			case OFFSET.ITEMS.TRAPS + 12 : //paperyoshi trap china haha
				sendGlobalChatMessage("⚠️ China HaHa Trap applied (by: paperyoshi10)");
				trapList = [
					46753,
					46754,
					46859,
					46860,
					46861,
					46862,
					46863,
					46864,
					46755,
					46756,
					47394,
					47395,
					47396,
					47397,
					16248,
					26214,
					20254,
					20255,
					45000,
					46317,
					44947,
					44999,
					45152,
					45045,
					45164,
					45190,
					45313,
					45368,
					45369,
					45820,
					45896,
					46108,
					46211,
					46291,
					46313,
					46314,
					46315,
					46316,
					46760,
					46761,
					46763,
					46762,
					46764,
					46765,
					46766,
					46110,
					46788,
					46711,
					46111,
					46712,
					48001,
					48002,
					47999,
					16082,
					16083,
					18089,
					18434,
					18090,
					19945,
					20043,
					20415,
					20912,
					46778,
					46779,
					47004,
					46784,
					46781,
					46782,
					46783,
					47019,
					47565,
					47566,
					47567,
					47568,
					47569,
					47570,
					47798,
					48024,
					48025,
					46715,
					46716,
					46790,
					46789,
					46792,
					46791,
					46870,
					46871,
					46872,
					46873,
					46874,
					46875,
					46876,
					16240,
					18007,
					16241,
					16771,
					18477,
					16417,
					18465,
					16418,
					17816,
					49157,
					18466,
					18467,
					49159,
					49160,
					46739,
					46740,
					18453,
					18454,
					18455,
					18456,
					46717,
					46718,
					46785,
					46786,
					46787,
					16775,
					19840,
					38943,
					38944,
					46348,
					46349,
					46738,
					46737,
					46773,
					46774,
					46865,
					46866,
					46867,
					46868,
					46767,
					46768,
					46741,
					46746,
					46750,
					48621,
					46742,
					49324,
					49899,
					46743,
					46747,
					46751,
					48622,
					46749,
					49900,
					46744,
					46745,
					50201,
					46818,
					47954,
					46771,
					46772,
					47953,
					48137,
					50321,
					50322,
					46735,
					46736,
					46803,
					46802,
					46732,
					46731,
					46720,
					46721,
					48052,
					48053,
					47941,
					46691,
					47942,
					47943,
					47944,
					47945,
					47946,
					27837,
					27838,
					50135,
					50136,
					50311,
					5435,
				];
				shuffle(trapList);
				for (let index of songListIndex) {
					songListNew[index] = {
						connectUp: false,
						locked: false,
						annSongId: trapList.pop()
					};
				}
                break;
        }
    }

    quizBlock.blocks = songListNew;

    //Update currentList for use with annsongid unique correct checks
    currentList = [];
    for (let song of songListNew) {
        currentList.push(song.annSongId);
    }

    if (trapBlocked) {
        // Trap Block will play 10 songs, add 9 placeholders to align normal annsongids
        curentList.splice(songListIndex[0]+1,0,0,0,0,0,0,0,0,0,0);
    }

    pendingQuizData = data;
    isWaitingForQuizList = true;
    quizListAttempts = 0;
    requestQuizList();
}

function shuffle(array) {
    let m = array.length, t, i;
    while (m) {
        i = Math.floor(Math.random() * m--);

        t = array[m];
        array[m] = array[i];
        array[i] = t;
    }
	
    return array;
}

function sendSystemMessage(message) {
    if (gameChat && gameChat.systemMessage) {
        setTimeout(() => {
            gameChat.systemMessage(String(message))
        }, 1);
    } else {
        console.log("[AP] System message:", message);
    }
}

function sendGlobalChatMessage(message) {
    socket.sendCommand({
        type: "lobby",
        command: "game chat message",
        data: {msg: String(message), teamMessage: false}
    });
}

function requestQuizList() {
    quizListAttempts++;
    console.log(`[AP] Sending quiz list request - Attempt #${quizListAttempts}`);
    socket.sendCommand({
        command: "load builder quizzes",
        type: "quizCreator"
    });

    if (quizListAttempts < 5) {
        setTimeout(() => {
            if (isWaitingForQuizList) {
                console.log("[AP] No response received, retrying...");
                requestQuizList();
            }
        }, 2000);
    } else {
        isWaitingForQuizList = false;
        console.error("[AP] Failed to get quiz list after 5 attempts");
        sendSystemMessage("Failed to load quiz list after multiple attempts");
    }
}

function handleQuizListResponse(payload) {
    if (!isWaitingForQuizList) {
        console.log("[AP] Ignoring quiz list response (not waiting)");
        return;
    }

    isWaitingForQuizList = false;
    const quizzes = payload.data?.quizzes || payload.quizzes || [];

    // Find existing quiz by exact name match
    const quizName = pendingQuizData?.command?.data?.quizSave?.name;
    let existingQuiz = null;
    if (quizName) {
        existingQuiz = quizzes.find(q => q.name === quizName);
		// If no existing match, find any quiz that starts with AP
        if (!existingQuiz && quizName.startsWith("AP ")) {
            existingQuiz = quizzes.find(q => q.name.startsWith("AP "));
        }
    }

    if (existingQuiz) {
        console.log("[AP] Found existing quiz:", existingQuiz.name, "ID:", existingQuiz.customQuizId);
        saveQuiz(pendingQuizData, existingQuiz.customQuizId);
    } else {
        console.log("[AP] No existing quiz found, creating new one");
        saveQuiz(pendingQuizData, null);
    }

    pendingQuizData = null;
}

function saveQuiz(data, quizId) {
    const command = JSON.parse(JSON.stringify(data.command));

    if (quizId !== null) {
        command.data.quizId = quizId;
	}

    console.log("[AP] Full save command to send to AMQ: ", JSON.stringify(command, null, 2));

    // Temporarily unbind AMQ's quiz save listener to prevent errors when quiz creator UI isn't open
    // AMQ's customQuizCreator.quizSaveListener tries to access modal data that doesn't exist
    // when we save directly without opening the quiz creator UI
    let amqListenerUnbound = false;
    try {
        if (typeof customQuizCreator !== 'undefined' && customQuizCreator.quizSaveListener) {
            customQuizCreator.quizSaveListener.unbindListener();
            amqListenerUnbound = true;
            console.log("[AP] Temporarily unbound AMQ quiz save listener");
        }
    } catch (e) {
        console.warn("[AP] Could not unbind AMQ quiz save listener:", e);
    }

    socket.sendCommand(command);

    console.log("[AP] Save quiz command sent");

    // Rebind AMQ's listener after a short delay to allow our listener to handle the response first
    if (amqListenerUnbound) {
        setTimeout(() => {
            try {
                if (typeof customQuizCreator !== 'undefined' && customQuizCreator.quizSaveListener) {
                    customQuizCreator.quizSaveListener.bindListener();
                    console.log("[AP] Rebound AMQ quiz save listener");
                }
            } catch (e) {
                console.warn("[AP] Could not rebind AMQ quiz save listener:", e);
            }
        }, 3000);
    }
}

function applyQuizToLobby(quizId, quizName) {
    console.log("[AP] Applying quiz to lobby, quiz ID:", quizId, "quiz name:", quizName);

    const communityModeCommand = {
        type: "lobby",
        command: "change game settings",
        data: {
			settingChanges: {},
            communityMode: true
        }
    };
	console.log("[AP] Sending community mode command: ", communityModeCommand);
    socket.sendCommand(communityModeCommand);

    setTimeout(() => {
        console.log("[AP] Sending select custom quiz command, quiz ID:", quizId);
        const selectQuizCommand = {
            command: "select custom quiz",
            type: "lobby",
            data: {
                quizId: quizId
            }
        };
        socket.sendCommand(selectQuizCommand);

        console.log("[AP] Quiz applied");
		sendGlobalChatMessage(`✅ ${gameOptions.quiz_types[currentIndex - 1] || "Final"} Quiz ready! Press Start to begin.`);
    }, 500);
}

function setupListeners() {
    console.log("[AP] Setting up event listeners");
	
    new Listener("quiz end result", (payload) => {
        // Reset quizLoaded to re-bind start button
        quizLoaded = false;
		// Played through first trap, cycle to next trap in queue
		let playedTrap = queuedTraps[0];
		let resolvedTraps = queuedTraps.filter(traps => traps != playedTrap);
		queuedTraps = resolvedTraps;
		console.log(`[AP] Traps cycled, removing ${playedTrap}`);
		
		// Resolve trap amnesty in inventory
        if (trapAmnesty === true) {
            shuffle(queuedTraps);
			playedTrap = queuedTraps[0];
			resolvedTraps = queuedTraps.filter(traps => traps != playedTrap);
			queuedTraps = resolvedTraps;
			console.log(`[AP] Trap Amnesty resolved, also removing ${playedTrap}`);
        }
		console.log("[AP] Current Trap List: ", queuedTraps);
        save();
    }).bindListener();

    new Listener("quiz over", (payload) => {
        // Reset quizLoaded to re-bind start button
        quizLoaded = false;

        if (amqAPEnabled) {
            generateCommand();
        }

    }).bindListener();

    new Listener("custom quiz selected", (payload) => {
        console.log("[AP] Custom quiz selected event received: ", payload);
        const quizDesc = payload.data?.quizDescription || payload.quizDescription;
        if (quizDesc) {
            selectedCustomQuizName = quizDesc.name;
        }
    }).bindListener();

    new Listener("load builder quizzes", (payload) => {
        handleQuizListResponse(payload);
    }).bindListener();

    new Listener("save custom quiz", (payload) => {
        console.log("[AP] Save custom quiz response received: ", payload);

        if (payload.success) {
            const newQuizId = payload.quizId;
            const quizName = payload.quizSave?.name || "Unknown Quiz";
            console.log(`[AP] Quiz saved successfully with ID: ${newQuizId}`);

			// Set quizLoaded flag to allow start button
            quizLoaded = true;
			
            applyQuizToLobby(newQuizId, quizName);
            save();

        } else {
            console.error("[AP] Save quiz command failed:", payload);
            messageDisplayer.displayMessage(
				"Quiz Save Failed",
				"The quiz failed to save. This is likely due to insufficient community quiz slots (need at least 1). Please delete an old quiz and try again."
			);
        }
    }).bindListener();

    new Listener("Game Starting", (payload) => {
        // Disable script in restricted modes
        if (shouldDisableScript()) {
            console.log("[AP] Script disabled: Jam, Ranked, or Themed mode detected");
            return;
        }

        if (amqAPEnabled && selectedCustomQuizName && selectedCustomQuizName.startsWith("AP ")) {
            console.log("[AP] Game starting");
        }
        currentSongNumber = 0;
        correctCount = [];
    }).bindListener();

	// ENDGAME: Make AMQ chat work with archipelago client
	new Listener("game chat update", (payload) => {
        for (let message of payload.messages) {
            // Check if message is a command
            const msgLower = message.message.toLowerCase();
            if (msgLower.startsWith('/ap')) {
				// Check if sender in lobby and is host
				if (typeof lobby !== 'undefined' && lobby.inLobby) {
					const senderPlayer = Object.values(quiz?.players || {}).find(p => p._name === payload.sender);
					// Check if sender is host: either player object has host flag, or sender is self and lobby says we're host
					const isHost = senderPlayer?.host === true || (payload.sender === selfName && lobby.isHost === true);

					if (isHost) {
						handleChatCommand(msgLower);
					} else if (payload.sender === selfName) {
						// If self but not host, show error
						sendSystemMessage("⚠️ Only the room host can use AP commands.");
					}
				} else if (payload.sender === selfName) {
					// If not in lobby but command is from self, try to handle it anyway
					// i.e. reconnect command when host gets passed
					handleChatCommand(msgLower);
				}
			}
        }
    }).bindListener();

    new Listener("Game Chat Message", (payload) => {
        const msgLower = payload.message.toLowerCase();
		// Check if message is a command
        if (msgLower.startsWith('/ap')) {

            // Check if sender in lobby and is host
            if (typeof lobby !== 'undefined' && lobby.inLobby) {
                const senderPlayer = Object.values(quiz?.players || {}).find(p => p._name === payload.sender);
                // Check if sender is host: either player object has host flag, or sender is self and lobby says we're host
                const isHost = senderPlayer?.host === true || (payload.sender === selfName && lobby.isHost === true);

                if (isHost) {
                    handleChatCommand(msgLower);
                } else if (payload.sender === selfName) {
                    // If self but not host, show error
                    sendSystemMessage("⚠️ Only the room host can use AP commands.");
                }
            } else if (payload.sender === selfName) {
                // If not in lobby but command is from self, try to handle it anyway
				// i.e. reconnect command when host gets passed
                handleChatCommand(msgLower);
            }
        }
    }).bindListener();

    new Listener("play next song", (payload) => {
        if (payload && payload.songNumber) {
            currentSongNumber = payload.songNumber;
            console.log(`[AP] Current song number: ${currentSongNumber}`);
        }
    }).bindListener();

    new Listener("answer results", (data) => {
		// Check if amqAP enabled and an AP quiz is loaded
        if (!amqAPEnabled || !selectedCustomQuizName || !selectedCustomQuizName.startsWith("AP ")) {
            return;
        }

        // Only host can send AP checks
        if (typeof lobby !== 'undefined' && lobby.inLobby && !lobby.isHost) {
            return;
        }

        let isCorrect = quiz.isSpectator ? false : data.players.find(player => player.gamePlayerId === quiz.ownGamePlayerId)?.correct;
        if (isCorrect) {
			
			let currentSongId = currentList[currentSongNumber - 1];
			
			// Add to correctCount length
            if (!correctCount.includes(currentSongNumber)) {
                correctCount.push(currentSongNumber);
            }

			// Song Sanity Checks
            if (songList[0]?.includes(currentSongId) && !correctList.includes(currentSongId)) {
                console.log(`[AP] Unique Correct annSongId: [${currentSongId}]`);
                correctList.push(currentSongId);
                try {
                    sendCheckIdToAp(OFFSET.LOCATIONS.SONG + correctList.length);
                } catch (e) {
                    console.error(`[AP] Check ${OFFSET.LOCATIONS.SONG + correctList.length} did not send`);
                    correctList.pop();
                }
            }
			// High Score Checks
            if (correctCount.length > (highScore[currentIndex] ??= [])) {
                console.log(`[AP] New High Score for Quiz ${currentIndex}: [${correctCount.length}/${songList[currentIndex].length}]`);
                if (currentIndex == 0) {
                    try {
                        sendCheckIdToAp(correctCount.length + OFFSET.LOCATIONS.FINAL);
                        highScore[currentIndex] = correctCount.length;
                    } catch (e) {
                        console.error(`[AP] Check ${correctCount.length + OFFSET.LOCATIONS.FINAL} did not send`);
                        correctCount.pop();
                    }
                } else {
                    try {
                        sendCheckIdToAp(correctCount.length + OFFSET.LOCATIONS.QUIZ + (100000 * currentIndex));
                        highScore[currentIndex] = correctCount.length;
                    } catch (e) {
                        console.error(`[AP] Check ${correctCount.length + OFFSET.LOCATIONS.QUIZ + (100000 * currentIndex)} did not send`);
                        correctCount.pop();
                    }
					// Check for quiz clears
					if (highScore[currentIndex] >= Math.ceil(gameOptions.quiz_counts[currentIndex - 1] * gameOptions.quiz_goal / 100) && !clearItems.includes(currentIndex)) {
						clearItems.push(currentIndex);
						console.log(`[AP] Quiz ${currentIndex} cleared!`, clearItems);
					}
                }
				console.log(
`[AP] High Scores Updated!
Current Quiz (${currentIndex}): ${highScore[currentIndex]}/${songList[currentIndex].length}
All High Scores: ${highScore}`
				);
			}
            save();
        }
    }).bindListener();

    console.log("[AP] Event listeners set up complete");
}

function handleChatCommand(msg) {
	console.log("[AP] Chat message from self:", msg);

	const parts = msg.split(" ");

	if (shouldDisableScript()) {
			sendSystemMessage("⚠️ AMQArchipelago is disabled in Jam, Ranked, and Themed modes.");
			amqAPEnabled = false;
			updateToggleButton();
			return;
	}

	// Only host can toggle AMQ AP via command
	if (typeof lobby !== 'undefined' && lobby.inLobby && !lobby.isHost) {
		sendSystemMessage("⚠️ Only the room host can enable or configure AMQArchipelago.");
		return;
	}

	if (parts[1] === "reconnect") {
		console.log("[AP] Reconnect command received");

		// Disable script in restricted modes (Jam, Ranked, Themed)

		amqAPEnabled = true;
		updateToggleButton();
        selectedCustomQuizName = "AP Reconnect";
		sendSystemMessage(`AMQArchipelago ${amqAPEnabled ? "enabled" : "disabled"}`);
    }
	else {
		window.client.messages.say(msg.slice(4));
	}
}

function createHubModalHTML() {
  return `
        <div class="modal fade" id="amqAPHubModal" tabindex="-1" role="dialog">
            <div class="modal-dialog" role="document" style="width: 1000px;">
                <div class="modal-content">
                    <div class="modal-header">
                        <button type="button" class="close" data-dismiss="modal" aria-label="Close">
                            <span aria-hidden="true">&times;</span>
                        </button>
                        <h2 class="modal-title">AP Hub</h2>
                    </div>
                    <div class="modal-body" style="display: flex; justify-content: space-around; gap: 20px; padding: 30px;">
                        <!-- AP Quiz Select -->
                        <div id="amqAPQuizSelect" class="gmsModeContainer clickAble" style="flex: 1; position: relative;">
                             <img class="gmsModeImage" src="https://cdn.animemusicquiz.com/v1/ui/game-categories/250px/solo.webp">
                             <div class="gmsModeDescription">
                                 Select AP Quiz Type, clear at ${gameOptions.quiz_goal}% correct
                             </div>
                             <div class="gmsModeName">
                                 AP Quiz
                             </div>
                             <div class="amqAPHubOverlay" style="overflow-y: auto; display: none; position: absolute; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.9); flex-direction: column; justify-content: flex-start; align-items: center; gap: 10px; border-radius: 10px; z-index: 10;">
                                 <button class="btn btn-primary amqAPHubQuizBtn Quiz01" style="width: 80%; margin-top: 25px;">${gameOptions.quiz_types[0] || "N/A"} [${highScore[1] || 0} / ${songList[1]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPHubQuizBtn Quiz02" style="width: 80%;">${gameOptions.quiz_types[1] || "N/A"} [${highScore[2] || 0} / ${songList[2]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPHubQuizBtn Quiz03" style="width: 80%;">${gameOptions.quiz_types[2] || "N/A"} [${highScore[3] || 0} / ${songList[3]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPHubQuizBtn Quiz04" style="width: 80%;">${gameOptions.quiz_types[3] || "N/A"} [${highScore[4] || 0} / ${songList[4]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPHubQuizBtn Quiz05" style="width: 80%;">${gameOptions.quiz_types[4] || "N/A"} [${highScore[5] || 0} / ${songList[5]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPHubQuizBtn Quiz06" style="width: 80%;">${gameOptions.quiz_types[5] || "N/A"} [${highScore[6] || 0} / ${songList[6]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPHubQuizBtn Quiz07" style="width: 80%;">${gameOptions.quiz_types[6] || "N/A"} [${highScore[7] || 0} / ${songList[7]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPHubQuizBtn Quiz08" style="width: 80%;">${gameOptions.quiz_types[7] || "N/A"} [${highScore[8] || 0} / ${songList[8]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPHubQuizBtn Quiz09" style="width: 80%;">${gameOptions.quiz_types[8] || "N/A"} [${highScore[9] || 0} / ${songList[9]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPHubQuizBtn Quiz10" style="width: 80%;">${gameOptions.quiz_types[9] || "N/A"} [${highScore[10] || 0} / ${songList[10]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPHubQuizBtn Quiz11" style="width: 80%;">${gameOptions.quiz_types[10] || "N/A"} [${highScore[11] || 0} / ${songList[11]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPHubQuizBtn Quiz12" style="width: 80%;">${gameOptions.quiz_types[11] || "N/A"} [${highScore[12] || 0} / ${songList[12]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPHubQuizBtn Quiz13" style="width: 80%;">${gameOptions.quiz_types[12] || "N/A"} [${highScore[13] || 0} / ${songList[13]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPHubQuizBtn Quiz14" style="width: 80%;">${gameOptions.quiz_types[13] || "N/A"} [${highScore[14] || 0} / ${songList[14]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPHubQuizBtn Quiz15" style="width: 80%;">${gameOptions.quiz_types[14] || "N/A"} [${highScore[15] || 0} / ${songList[15]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPHubQuizBtn Quiz16" style="width: 80%;">${gameOptions.quiz_types[15] || "N/A"} [${highScore[16] || 0} / ${songList[16]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPHubQuizBtn Quiz17" style="width: 80%;">${gameOptions.quiz_types[16] || "N/A"} [${highScore[17] || 0} / ${songList[17]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPHubQuizBtn Quiz18" style="width: 80%;">${gameOptions.quiz_types[17] || "N/A"} [${highScore[18] || 0} / ${songList[18]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPHubQuizBtn Quiz19" style="width: 80%;">${gameOptions.quiz_types[18] || "N/A"} [${highScore[19] || 0} / ${songList[19]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPHubQuizBtn Quiz20" style="width: 80%;">${gameOptions.quiz_types[19] || "N/A"} [${highScore[20] || 0} / ${songList[20]?.length || 0}]</button>
                                 <button class="btn btn-sm btn-danger amqAPHubBackBtn" style="margin-top: 10px;">Back</button>
                             </div>
                        </div>

						<!-- AP Genre Quiz Select -->
                        <div id="amqAPGenreQuizSelect" class="gmsModeContainer clickAble" style="flex: 1; position: relative;">
                             <img class="gmsModeImage" src="https://animemusicquiz.com/cdn/v1/ui/game-categories/250px/jam.webp">
                             <div class="gmsModeDescription">
                                 Select AP Genre Quiz Type
								 <br> Currently WIP
                             </div>
                             <div class="gmsModeName">
                                 Genre Quiz [WIP]
                             </div>
                             <div class="amqAPHubOverlay" style="overflow-y: auto; display: none; position: absolute; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.9); flex-direction: column; justify-content: flex-start; align-items: center; gap: 10px; border-radius: 10px; z-index: 10;">
                                 <button class="btn btn-primary amqAPGenreQuizBtn Quiz01" style="width: 80%; margin-top: 25px;">${gameOptions.quiz_types[0] || "N/A"} [${highScore[1] || 0} / ${songList[1]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPGenreQuizBtn Quiz02" style="width: 80%;">${gameOptions.quiz_types[1] || "N/A"} [${highScore[2] || 0} / ${songList[2]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPGenreQuizBtn Quiz03" style="width: 80%;">${gameOptions.quiz_types[2] || "N/A"} [${highScore[3] || 0} / ${songList[3]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPGenreQuizBtn Quiz04" style="width: 80%;">${gameOptions.quiz_types[3] || "N/A"} [${highScore[4] || 0} / ${songList[4]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPGenreQuizBtn Quiz05" style="width: 80%;">${gameOptions.quiz_types[4] || "N/A"} [${highScore[5] || 0} / ${songList[5]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPGenreQuizBtn Quiz06" style="width: 80%;">${gameOptions.quiz_types[5] || "N/A"} [${highScore[6] || 0} / ${songList[6]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPGenreQuizBtn Quiz07" style="width: 80%;">${gameOptions.quiz_types[6] || "N/A"} [${highScore[7] || 0} / ${songList[7]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPGenreQuizBtn Quiz08" style="width: 80%;">${gameOptions.quiz_types[7] || "N/A"} [${highScore[8] || 0} / ${songList[8]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPGenreQuizBtn Quiz09" style="width: 80%;">${gameOptions.quiz_types[8] || "N/A"} [${highScore[9] || 0} / ${songList[9]?.length || 0}]</button>
                                 <button class="btn btn-primary amqAPGenreQuizBtn Quiz10" style="width: 80%;">${gameOptions.quiz_types[9] || "N/A"} [${highScore[10] || 0} / ${songList[10]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPGenreQuizBtn Quiz11" style="width: 80%;">${gameOptions.quiz_types[10] || "N/A"} [${highScore[11] || 0} / ${songList[11]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPGenreQuizBtn Quiz12" style="width: 80%;">${gameOptions.quiz_types[11] || "N/A"} [${highScore[12] || 0} / ${songList[12]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPGenreQuizBtn Quiz13" style="width: 80%;">${gameOptions.quiz_types[12] || "N/A"} [${highScore[13] || 0} / ${songList[13]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPGenreQuizBtn Quiz14" style="width: 80%;">${gameOptions.quiz_types[13] || "N/A"} [${highScore[14] || 0} / ${songList[14]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPGenreQuizBtn Quiz15" style="width: 80%;">${gameOptions.quiz_types[14] || "N/A"} [${highScore[15] || 0} / ${songList[15]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPGenreQuizBtn Quiz11" style="width: 80%;">${gameOptions.quiz_types[15] || "N/A"} [${highScore[16] || 0} / ${songList[16]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPGenreQuizBtn Quiz12" style="width: 80%;">${gameOptions.quiz_types[16] || "N/A"} [${highScore[17] || 0} / ${songList[17]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPGenreQuizBtn Quiz13" style="width: 80%;">${gameOptions.quiz_types[17] || "N/A"} [${highScore[18] || 0} / ${songList[18]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPGenreQuizBtn Quiz14" style="width: 80%;">${gameOptions.quiz_types[18] || "N/A"} [${highScore[19] || 0} / ${songList[19]?.length || 0}]</button>
								 <button class="btn btn-primary amqAPGenreQuizBtn Quiz15" style="width: 80%;">${gameOptions.quiz_types[19] || "N/A"} [${highScore[20] || 0} / ${songList[20]?.length || 0}]</button>
                                 <button class="btn btn-sm btn-danger amqAPHubBackBtn" style="margin-top: 10px;">Back</button>
                             </div>
                        </div>

                        <!-- Final Quiz -->
                        <div id="amqAPHubFinalQuiz" class="gmsModeContainer clickAble" style="flex: 1;" data-dismiss="modal">
                             <img class="gmsModeImage" src="https://cdn.animemusicquiz.com/v1/ui/game-categories/250px/nexus.webp">
                             <div class="gmsModeDescription">
                                <br><br><br><br><br>Required Quiz Clears to unlock: ${Math.ceil(gameOptions.quiz_types.length * gameOptions.final_quiz_unlock / 100)}
                             </div>
                             <div id="amqAPHubFinalQuizName" class="gmsModeName">
                                 Final Quiz
                             </div>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <div style="float: left;">
                             <button type="button" class="btn btn-danger" id="amqAPHubDisableBtn">Disable AMQ AP</button>
                        </div>
                        <button type="button" class="btn btn-default" data-dismiss="modal">Close</button>
                    </div>
                </div>
            </div>
        </div>
    `;
}

function createUI() {
    console.log("[AP] Creating UI elements...");

    if ($("#amqAPToggle").length > 0) {
        console.log("[AP] Toggle button already exists, skipping creation");
        return;
    }

    // Add AP button
    $("#lobbyPage .topMenuBar").append(`<div id="amqAPToggle" class="clickAble topMenuButton topMenuMediumButton"><h3>AMQ AP</h3></div>`);
    $("#amqAPToggle").click(() => {
        console.log("[AP] AP button clicked");

        // Only allow host to open AMQ AP hub
        if (typeof lobby !== 'undefined' && lobby.inLobby && !lobby.isHost) {
            sendSystemMessage("⚠️ Only the room host can enable or configure AMQArchipelago.");
            return;
        }

        console.log("[AP] Opening AP Hub");
        updateQuizButtons();
		$("#amqAPHubModal").modal("show");
    });

    updateToggleButton();
    applyStyles();

	const hubModal = $(createHubModalHTML());

	const gameContainer = $("#gameContainer");
	const targetContainer = gameContainer.length > 0 ? gameContainer : $("body");

	// Append Hub modal
	if ($("#amqAPHubModal").length === 0) {
		targetContainer.append(hubModal);
		console.log("[AP] Hub modal appended");
		attachHubHandlers();
	}
}

function attachHubHandlers() {
	// Final Quiz Select - Load Final Quiz
	$("#amqAPHubFinalQuiz").click(() => {
		console.log("[AP] Final Quiz selected");

		if (typeof lobby !== 'undefined' && lobby.inLobby && !lobby.isHost) {
			sendSystemMessage("⚠️ Only the room host can enable or configure AMQ Archipelago.");
			$("#amqAPHubModal").modal("hide");
			return;
		}
		
		// Check for Final Quiz Unlocked state
        if (finalQuizEnabled === "Locked") {
			messageDisplayer.displayMessage(
				"Final Quiz Locked",
				`Required Quiz Clears: ${clearItems.length} / ${Math.ceil(gameOptions.quiz_types.length * gameOptions.final_quiz_unlock / 100)}`
			);
            return;
        }

		amqAPEnabled = true;
		currentIndex = 0;
		updateToggleButton();
		generateCommand();

	});

	// Quiz Select - Show Overlay
	$("#amqAPQuizSelect").click(function (e) {
		//Ignore clicks inside overlay
		if ($(e.target).closest('.amqAPHubOverlay').length) return;

		$(".amqAPHubOverlay").hide();
		$(this).find(".amqAPHubOverlay").css("display", "flex");
	});

	// Genre Quiz Select - Show Overlay
	/*
	$("#amqAPGenreQuizSelect").click(function (e) {
		//Ignore clicks inside overlay
		if ($(e.target).closest('.amqAPHubOverlay').length) return;

		$(".amqAPHubOverlay").hide();
		$(this).find(".amqAPHubOverlay").css("display", "flex");
	});
	*/

	// Back Buttons in Overlay
	$(document).on('click', '.amqAPHubBackBtn', function (e) {
		e.stopPropagation();
		$(".amqAPHubOverlay").hide();
	});

	// Genre Quiz Button Select - Load Quiz
	/*
	$(document).on('click', '.amqAPGenreQuizBtn', function (e) {
		e.stopPropagation();

		if (typeof lobby !== 'undefined' && lobby.inLobby && !lobby.isHost) {
			sendSystemMessage("⚠️ Only the room host can enable or configure AMQ Archipelago.");
			$("#amqAPHubModal").modal("hide");
			return;
		}

		$("#amqAPHubModal").modal("hide");

		console.log("[AP] Genre Quiz Select Button Pressed");

		amqAPEnabled = true;
		currentIndex = Number(e.target.className.slice(-2));
		updateToggleButton();
		generateCommand();
	});
	*/
	
	// Quiz Button Select - Load Quiz
	$(document).on('click', '.amqAPHubQuizBtn', function (e) {
		e.stopPropagation();

		if (typeof lobby !== 'undefined' && lobby.inLobby && !lobby.isHost) {
			sendSystemMessage("⚠️ Only the room host can enable or configure AMQ AP.");
			$("#amqAPHubModal").modal("hide");
			return;
		}

		$("#amqAPHubModal").modal("hide");
		
		currentIndex = Number(e.target.className.slice(-2));
		console.log(`[AP] Quiz ${currentIndex} Select button pressed`);

		amqAPEnabled = true;
		updateToggleButton();
		generateCommand();
	});

	// Disable AMQ AP Button handler
	$("#amqAPHubDisableBtn").click(function () {
		console.log("[AP Hub] Disable AMQ AP clicked");

		// Only host can disable AMQ AP
	    if (typeof lobby !== 'undefined' && lobby.inLobby && !lobby.isHost) {
			sendSystemMessage("⚠️ Only the room host can enable or configure AMQ Archipelago.");
			$("#amqPlusHubModal").modal("hide");
			return;
		}

		amqAPEnabled = false;
		updateToggleButton();
		sendSystemMessage("AMQ Archipelago mode disabled");
		$("#amqAPHubModal").modal("hide");
        window.client.socket.disconnect();
        fields.disabled = false;
        consoleInput.disabled = true;
        document.getElementById("apHintFields").disabled = true;
	});
}

function updateToggleButton() {
    console.log("[AP] Updating toggle button, enabled: ", amqAPEnabled);

    // Disable AP if in restricted modes
    if (shouldDisableScript()) {
        amqAPEnabled = false;
        console.log("[AP] AMQ Archipelago disabled due to restricted mode (Jam/Ranked/Themed)");
    }

    if (amqAPEnabled) {
        $("#amqAPToggle").css({
            "background-color": "rgba(46, 125, 50, 1)",
            "border": "1px solid rgba(46, 125, 50, 1)"
        });
    } else {
        $("#amqAPToggle").css({
            "background-color": "",
            "border": ""
        });
    }
}

function updateQuizButtons() {
	console.log("[AP] Updating quiz buttons...");

    // Final Quiz Unlock
	console.log(
		"Final Quiz Enabled: ", finalQuizEnabled,
		"Clear Items: ", clearItems,
		"Required Clear #: ", Math.ceil(gameOptions.quiz_types.length * gameOptions.final_quiz_unlock / 100)
		);
    if (finalQuizEnabled === "Locked" && clearItems.length >= Math.ceil(gameOptions.quiz_types.length * gameOptions.final_quiz_unlock / 100)) {
        finalQuizEnabled = "Unlocked";
		console.log("[AP] Requirements for unlocking Final Quiz have been fulfilled");
        messageDisplayer.displayMessage("Final Quiz Unlocked");
        sendSystemMessage("Final Quiz Unlocked!!");
    }

    let button = document.querySelectorAll('.amqAPHubQuizBtn');
    button.forEach (function(button, index) {

		// Disable locked quiz buttons if progressive quiz option enabled
		if (gameOptions.progressive_quizzes) {
			button.disabled = true;
			let quizUnlockId = OFFSET.ITEMS.QUIZ + index + 1
			if (receivedItems.includes(quizUnlockId)) {
				button.disabled = false;
			}
		}

		// Check for Quiz Clear items
		if (gameOptions.final_quiz_unlock > 0 && clearItems.includes(index + 1)) {
			button.textContent = `✅ ${gameOptions.quiz_types[index] || "N/A"} [${highScore[index + 1] || 0} / ${songList[index + 1]?.length || 0}]`
		} else {
			button.textContent = `${gameOptions.quiz_types[index] || "N/A"} [${highScore[index + 1] || 0} / ${songList[index + 1]?.length || 0}]`
		}
		
		// Hide any unused quiz buttons
        if (button.textContent === "N/A [0 / 0]") {
			button.style.display = "none";
		} else {
			button.style.display = "block";
		}
    });
	 /*
	button = document.querySelectorAll('.amqAPGenreQuizBtn');
    button.forEach (function(button, index) {

		// Disable locked quiz buttons if progressive quiz option enabled
		if (gameOptions.progressive_quizzes) {
			button.disabled = true;
			let quizUnlockId = OFFSET.ITEMS.QUIZ + index + 1;
			if (receivedItems.includes(quizUnlockId)) {
				button.disabled = false;
			}
		}

		// Check for Quiz Clear items
		if (gameOptions.final_quiz_unlock > 0 && clearItems.includes(index + 51)) {
			button.textContent = `✅ ${gameOptions.quiz_types[index] || "N/A"} [${highScore[index + 1] || 0} / ${songList[index + 1]?.length || 0}]`;
		} else {
			button.textContent = `${gameOptions.quiz_types[index] || "N/A"} [${highScore[index + 1] || 0} / ${songList[index + 1]?.length || 0}]`;
		}
		
		// Hide any unused quiz buttons
		if (button.textContent === "N/A [0 / 0]") {
			button.style.display = "none";
		} else {
			button.style.display = "block";
		}
    });
	*/
	
	//Update Final Quiz Title
    document.getElementById('amqAPHubFinalQuizName').innerText =
		`Final Quiz
		(${finalQuizEnabled})
		[${highScore[0] || 0} / ${songList[0]?.length || 0}]`
}

function applyStyles() {
    $("#amqAPStyle").remove();
    let style = document.createElement("style");
    style.type = "text/css";
    style.id = "amqAPStyle";
    let text = `
        #amqAPToggle {
            position: absolute;
            right: calc(50% + 200px);
            width: 100px;
        }
    `;
    style.appendChild(document.createTextNode(text));
    document.head.appendChild(style);
}