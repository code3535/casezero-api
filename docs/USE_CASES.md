# Use Cases

## UC-1: Register and log in
- **Actor:** Player
- **Goal:** Get an account so progress and scores are saved.
- **Main steps:** 1) Open the site. 2) Choose "Register". 3) Enter name, email and password. 4) The system creates the account and logs the player in.
- **Error / alternative path:** Email already registered, invalid email or password shorter than 8 characters: the server rejects the request and the page shows the message. Wrong password on login: "Wrong email or password".
- **Result:** The player sees the case board and every later request is authenticated.

## UC-2: Investigate a location and collect evidence
- **Actor:** Player
- **Goal:** Find clues that point to the culprit.
- **Main steps:** 1) Click a location (e.g. "Security room"). 2) The server checks whether there is a clue the player has not found yet. 3) The clue appears in "Evidence collected".
- **Error / alternative path:** Location already searched: "No new clues found at this location." Unknown location: 404.
- **Result:** The clue is saved in the database for this player only.

## UC-3: Interrogate a suspect (AI feature)
- **Actor:** Player
- **Goal:** Learn what a suspect knows by asking questions.
- **Main steps:** 1) Select a suspect. 2) Type a question. 3) The backend sends the question and the suspect's allowed knowledge to Gemini. 4) The answer is checked against the rules. 5) The answer is shown in the chat and saved.
- **Error / alternative path:** If Gemini is down, times out, or the answer breaks a rule (confession, names the culprit, leaks the solution, breaks character), the suspect's stored fallback answer is shown instead and the event is counted for monitoring.
- **Result:** The player always gets an in-character answer and the conversation is stored.

## UC-4: Ask for a hint
- **Actor:** Player
- **Goal:** Get unstuck without being told the solution.
- **Main steps:** 1) Click "Get a hint". 2) The AI writes a short hint from the clues already found. 3) The hint is checked so it never names the culprit.
- **Error / alternative path:** AI failure or a rejected hint: a standard hint pointing to an unsearched location is shown.
- **Result:** The hint is shown; each hint lowers the final score by 5.

## UC-5: Make the final accusation
- **Actor:** Player
- **Goal:** Name the culprit and see the score.
- **Main steps:** 1) Pick a suspect. 2) Click "Accuse". 3) The server compares the choice with the stored solution.
- **Error / alternative path:** Wrong suspect: the solution stays hidden, the player keeps investigating, and each wrong attempt lowers the next score by 10.
- **Result:** Correct accusation reveals the motive and explanation, calculates the score and saves it in the history.

## UC-6: Monitor system health (Admin)
- **Actor:** Administrator
- **Goal:** Know when the system has a problem.
- **Main steps:** 1) Log in as admin. 2) Open the monitoring panel. 3) View the three metrics. 4) When a metric crosses its threshold a Telegram alert is sent.
- **Error / alternative path:** Telegram not configured: the alert is logged and the panel shows "Telegram NOT sent".
- **Result:** The team receives the alert with the metric, value, threshold and response steps.
