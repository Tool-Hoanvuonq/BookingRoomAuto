package com.vinpearl.booking;

import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.KeyFactory;
import java.security.PrivateKey;
import java.security.Signature;
import java.security.spec.PKCS8EncodedKeySpec;
import java.util.Base64;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

public class VinpearlSignatureService {

    private static VinpearlSignatureService instance;
    private PrivateKey privateKey;

    private VinpearlSignatureService(String pemFilePath) {
        try {
            this.privateKey = loadPrivateKeyFromPem(pemFilePath);
            System.out.println("[VinpearlSignatureService] Da nap thanh cong Khoa RSA 2048-bit tu file: " + pemFilePath);
        } catch (Exception e) {
            System.err.println("[VinpearlSignatureService] Loi khi nap khoa RSA: " + e.getMessage());
        }
    }

    public static synchronized VinpearlSignatureService getInstance(String pemFilePath) {
        if (instance == null) {
            instance = new VinpearlSignatureService(pemFilePath);
        }
        return instance;
    }

    private PrivateKey loadPrivateKeyFromPem(String pemPath) throws Exception {
        StringBuilder pemBuilder = new StringBuilder();
        try (BufferedReader br = new BufferedReader(new FileReader(pemPath))) {
            String line;
            while ((line = br.readLine()) != null) {
                if (line.contains("BEGIN PRIVATE KEY") || line.contains("END PRIVATE KEY") || line.trim().isEmpty()) {
                    continue;
                }
                pemBuilder.append(line.trim());
            }
        }
        byte[] keyBytes = Base64.getDecoder().decode(pemBuilder.toString());
        PKCS8EncodedKeySpec spec = new PKCS8EncodedKeySpec(keyBytes);
        KeyFactory kf = KeyFactory.getInstance("RSA");
        return kf.generatePrivate(spec);
    }

    public String signData(String data) throws Exception {
        if (privateKey == null) {
            throw new IllegalStateException("Khoa Private Key chua duoc khoi tao!");
        }
        Signature rsa = Signature.getInstance("SHA256withRSA");
        rsa.initSign(privateKey);
        rsa.update(data.getBytes(StandardCharsets.UTF_8));
        byte[] signatureBytes = rsa.sign();
        return Base64.getEncoder().encodeToString(signatureBytes);
    }

    public Map<String, Object> buildSignatureBtb(String dataToSign, Long timestamp, String nonce) throws Exception {
        long ts = (timestamp != null) ? timestamp : System.currentTimeMillis();
        String n = (nonce != null && !nonce.isEmpty()) ? nonce : UUID.randomUUID().toString();
        String keysign = signData(dataToSign);

        Map<String, Object> sigMap = new HashMap<>();
        sigMap.put("timestamp", ts);
        sigMap.put("nonce", n);
        sigMap.put("keysign", keysign);
        return sigMap;
    }
}
