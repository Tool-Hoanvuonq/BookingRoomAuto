package com.vinpearl.booking;

import java.io.OutputStream;
import java.io.InputStream;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Map;

public class VinpearlBookingClient {

    private static final String API_URL = "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create";
    private final String accessToken;
    private final String vin3sToken;
    private final VinpearlSignatureService signatureService;

    public VinpearlBookingClient(String accessToken, String vin3sToken, VinpearlSignatureService signatureService) {
        this.accessToken = accessToken;
        this.vin3sToken = vin3sToken;
        this.signatureService = signatureService;
    }

    public String buildVillaBookingPayload() {
        return "{\n" +
               "  \"arrivalDate\": \"2026-12-09T00:00:00Z\",\n" +
               "  \"departureDate\": \"2026-12-10T00:00:00Z\",\n" +
               "  \"benefitTypeString\": \"None\",\n" +
               "  \"distributionChannel\": \"402e1fd7-8d21-4383-9e85-6a18a2aa8844\",\n" +
               "  \"propertyCode\": \"VPRSHL\",\n" +
               "  \"propertyId\": \"9f474bc1-62f4-666b-1c63-7e7330412cfd\",\n" +
               "  \"reservations\": [\n" +
               "    {\n" +
               "      \"benefitTypeString\": \"None\",\n" +
               "      \"isPackagesSpecified\": false,\n" +
               "      \"isProfilesSpecified\": true,\n" +
               "      \"isRoomRatesSpecified\": true,\n" +
               "      \"isSpecialRequestSpecified\": true,\n" +
               "      \"profiles\": [\n" +
               "        {\n" +
               "          \"dbId\": \"\",\n" +
               "          \"email\": \"huynhsonghuong1604@gmail.com\",\n" +
               "          \"firstName\": \"Tan Thinh\",\n" +
               "          \"gender\": \"other\",\n" +
               "          \"identityID\": \"00000000-0000-0000-0000-000000000000\",\n" +
               "          \"lastName\": \"Huynh\",\n" +
               "          \"nationality\": \"VN\",\n" +
               "          \"phoneNumber\": \"+84908072486\",\n" +
               "          \"profileRefID\": \"00000000-0000-0000-0000-000000000000\",\n" +
               "          \"profileType\": \"Booker\",\n" +
               "          \"referenceIds\": [{\"name\": \"phone\", \"value\": \"908072486\"}, {\"name\": \"phoneCode\", \"value\": \"84\"}]\n" +
               "        }\n" +
               "      ],\n" +
               "      \"roomOccupancy\": {\"numberOfAdult\": 1, \"numberOfChild\": 0, \"numberOfInfant\": 0},\n" +
               "      \"roomRates\": [\n" +
               "        {\n" +
               "          \"allotmentId\": \"04ed8c78-c5e2-423e-80b6-0313e8396685\",\n" +
               "          \"ratePlanCode\": \"VCBBCD\",\n" +
               "          \"ratePlanRefID\": \"797d1027-993b-4811-bd10-f407d269642b\",\n" +
               "          \"roomTypeCode\": \"KDLN\",\n" +
               "          \"roomTypeName\": \"Deluxe King\",\n" +
               "          \"roomTypeRefID\": \"591765a2-536c-a02b-3ff0-8c2baf514f2e\",\n" +
               "          \"stayDate\": \"2026-12-09T00:00:00Z\"\n" +
               "        }\n" +
               "      ],\n" +
               "      \"specialRequests\": [{\"requestContent\": \" \", \"requestType\": \"BookerInstruction\"}],\n" +
               "      \"totalAmount\": {\"amount\": 2379000.0, \"currencyCode\": \"VND\"}\n" +
               "    }\n" +
               "  ],\n" +
               "  \"specialRequests\": [],\n" +
               "  \"villaInfo\": {\n" +
               "    \"point\": 20,\n" +
               "    \"stayNight\": 1,\n" +
               "    \"userEmail\": \"huynhsonghuong1604@gmail.com\",\n" +
               "    \"userId\": \"08db08b6-15c2-64ef-8052-a06fa96bcbfe\",\n" +
               "    \"villaOwnerId\": \"98c78653-1bca-4767-8cf0-cd7dac4949a9\"\n" +
               "  }\n" +
               "}";
    }

    public String sendBookingRequest(String integrityToken) throws Exception {
        String payload = buildVillaBookingPayload();

        // 1. Ky so du lieu payload
        Map<String, Object> sigBtb = signatureService.buildSignatureBtb(payload, null, null);
        String sigJson = String.format("{\"timestamp\":%d,\"nonce\":\"%s\",\"keysign\":\"%s\"}",
                sigBtb.get("timestamp"), sigBtb.get("nonce"), sigBtb.get("keysign"));

        // 2. Tao ket noi HTTP
        URL url = new URL(API_URL);
        HttpURLConnection conn = (HttpURLConnection) url.openConnection();
        conn.setRequestMethod("POST");
        conn.setDoOutput(true);
        conn.setConnectTimeout(15000);
        conn.setReadTimeout(15000);

        // 3. Gan Headers
        conn.setRequestProperty("Content-Type", "application/json; charset=UTF-8");
        conn.setRequestProperty("Accept", "application/json");
        conn.setRequestProperty("Authorization", "bearer " + accessToken);
        conn.setRequestProperty("Vin3S-Authorization", "https://vin3s.au.auth0.com/api/v2 bearer " + vin3sToken);
        conn.setRequestProperty("User-Agent", "VinHMS/vinpearl_experience_android-6.2.2 (Build 2011261968; Android 12; SM-A115F)");
        conn.setRequestProperty("X-App-Platform", "android");
        conn.setRequestProperty("X-App-Version", "6.2.2");
        conn.setRequestProperty("X-Device-Model", "SM-A115F");
        conn.setRequestProperty("X-OS-Version", "12");
        conn.setRequestProperty("SignatureBtb", sigJson);

        if (integrityToken != null && !integrityToken.isEmpty()) {
            conn.setRequestProperty("X-Integrity-Token", integrityToken);
        }

        // 4. Gui Payload
        try (OutputStream os = conn.getOutputStream()) {
            byte[] input = payload.getBytes(StandardCharsets.UTF_8);
            os.write(input, 0, input.length);
        }

        // 5. Doc ket qua tra ve
        int status = conn.getResponseCode();
        InputStream is = (status >= 200 && status < 300) ? conn.getInputStream() : conn.getErrorStream();

        StringBuilder response = new StringBuilder();
        try (BufferedReader br = new BufferedReader(new InputStreamReader(is, StandardCharsets.UTF_8))) {
            String line;
            while ((line = br.readLine()) != null) {
                response.append(line);
            }
        }

        System.out.println("[VinpearlBookingClient] HTTP Status Code: " + status);
        return response.toString();
    }
}
