package com.vinpearl.booking;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class Main {

    public static void main(String[] args) {
        System.out.println("==========================================================");
        System.out.println("  VINPEARL BOOKING TOOL (JAVA EDITION) - 20 ĐIỂM VILLA");
        System.out.println("==========================================================");

        try {
            // 1. Doc file session_tokens.json (uu tien rieng trong JavaBookingTool/data, fallback sang BookingRoomAuto)
            String[] tokenCandidates = {
                "data/session_tokens.json",
                "session_tokens.json",
                "../BookingRoomAuto/data/session_tokens.json"
            };
            String tokensPath = null;
            for (String candidate : tokenCandidates) {
                if (new File(candidate).exists()) {
                    tokensPath = candidate;
                    break;
                }
            }
            if (tokensPath == null) {
                throw new java.io.FileNotFoundException("Khong tim thay session_tokens.json trong data/ hoac ../BookingRoomAuto/data/");
            }

            String tokensContent = new String(Files.readAllBytes(Paths.get(tokensPath)));
            String accessToken = extractJsonValue(tokensContent, "access_token");
            String vin3sToken = extractJsonValue(tokensContent, "vin3s_token");

            System.out.println("[*] Da doc Access Token: " + accessToken.substring(0, Math.min(25, accessToken.length())) + "...");
            System.out.println("[*] Da doc Vin3S Token: " + vin3sToken.substring(0, Math.min(25, vin3sToken.length())) + "...");

            // 2. Nap Private Key RSA-2048
            String keyPath = "vinpearl_private_key.pem";
            if (!new File(keyPath).exists()) {
                keyPath = "../BookingRoomAuto/api/vinpearl_private_key.pem";
            }
            VinpearlSignatureService sigService = VinpearlSignatureService.getInstance(keyPath);

            // 3. Khoi tao Client va goi API Dat phong
            VinpearlBookingClient client = new VinpearlBookingClient(accessToken, vin3sToken, sigService);
            System.out.println("[*] Dang gui request Dat phong Vinpearl Ha Long (09/12/2026 - 10/12/2026)...");

            String response = client.sendBookingRequest(null);
            System.out.println("\n[+] KET QUA PHAN HOI TU SERVER CLOUDHMS:");
            System.out.println(response);

        } catch (Exception e) {
            System.err.println("[!] Loi khi thuc thi Java: " + e.getMessage());
            e.printStackTrace();
        }
    }

    private static String extractJsonValue(String json, String key) {
        Pattern pattern = Pattern.compile("\"" + key + "\"\\s*:\\s*\"([^\"]+)\"");
        Matcher matcher = pattern.matcher(json);
        if (matcher.find()) {
            return matcher.group(1);
        }
        return "";
    }
}
