<?php
// This script acts as a secure proxy to the AI service.

// --- CONFIGURATION ---
// IMPORTANT: Keep your API key safe on the server. Do not expose it to the browser.
define('API_KEY', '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');
define('API_URL', 'https://openrouter.ai/api/v1/chat/completions');
define('HTTP_REFERER', 'https://your-website.com'); // Replace with your actual website URL
define('X_TITLE', 'Digital Health Companion');

// Set the content type of the response to JSON
header('Content-Type: application/json');

// Get the JSON data sent from the frontend JavaScript
$request_body = file_get_contents('php://input');
$request_data = json_decode($request_body, true);

// Check if the data is valid
if (json_last_error() !== JSON_ERROR_NONE || !isset($request_data['messages'])) {
    http_response_code(400); // Bad Request
    echo json_encode(['error' => 'Invalid JSON or missing messages payload.']);
    exit;
}

// Prepare the data payload for the AI service
$payload = json_encode([
    'model' => 'deepseek/deepseek-r1:free', // Or any other model you want to use
    'messages' => $request_data['messages']
]);

// Prepare the headers for the AI service request
$headers = [
    'Authorization: Bearer ' . API_KEY,
    'Content-Type: application/json',
    'HTTP-Referer: ' . HTTP_REFERER,
    'X-Title: ' . X_TITLE
];

// Use cURL to make the server-to-server API request
$ch = curl_init();
curl_setopt($ch, CURLOPT_URL, API_URL);
curl_setopt($ch, CURLOPT_POST, true);
curl_setopt($ch, CURLOPT_POSTFIELDS, $payload);
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);

// Execute the request
$response = curl_exec($ch);
$http_code = curl_getinfo($ch, CURLINFO_HTTP_CODE);

// Check for cURL errors
if (curl_errno($ch)) {
    http_response_code(500); // Internal Server Error
    echo json_encode(['error' => 'cURL Error: ' . curl_error($ch)]);
    curl_close($ch);
    exit;
}

// Close the cURL handle
curl_close($ch);

// Check for non-200 HTTP status codes from the AI service
if ($http_code !== 200) {
    // Forward the status code and response from the AI service
    http_response_code($http_code);
}

// Forward the AI service's response directly to the frontend
echo $response;

?>