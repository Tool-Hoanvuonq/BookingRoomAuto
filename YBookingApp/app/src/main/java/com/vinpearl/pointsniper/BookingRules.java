package com.vinpearl.pointsniper;

import java.text.Normalizer;
import java.time.LocalDate;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/* loaded from: classes.dex */
final class BookingRules {
    private static final Pattern HOTEL_ROOM = Pattern.compile("(?:phong )?(?:deluxe|grand deluxe|superior|standard|premium|premier|studio|penthouse|family room|executive suite|family suite|junior suite|grand suite|presidential suite|royal suite)(?: (?:room|king|twin|double|queen|single|ocean|sea|garden|pool|city|mountain|lake|view|balcony|terrace|bed|beds|with|huong|bien|vuon|giuong|don|doi|2))*");

    interface Tree<N> {
        N child(N n, int i);

        int childCount(N n);

        String id(N n);

        String text(N n);

        boolean visible(N n);
    }

    BookingRules() {
    }

    static boolean isHotelRoom(String str) {
        return HOTEL_ROOM.matcher(normalize(str)).matches();
    }

    static int selectRoomAction(int i, int i2, List<int[]> list) {
        int i3 = -1;
        for (int i4 = 0; i4 < list.size(); i4++) {
            int[] iArr = list.get(i4);
            if (iArr[1] > iArr[0] && iArr[0] >= i && iArr[1] <= i2) {
                if (i3 >= 0) {
                    return -1;
                }
                i3 = i4;
            }
        }
        return i3;
    }

    static int selectHotelRoom(List<String> list, String str, boolean z) {
        boolean z2 = "ANY".equalsIgnoreCase(str) || "ALL".equalsIgnoreCase(str);
        if (!z2) {
            for (int i = 0; i < list.size(); i++) {
                if (isHotelRoom(list.get(i)) && preferredHotelMatch(list.get(i), str)) {
                    return i;
                }
            }
        }
        if (z2 || z) {
            for (int i2 = 0; i2 < list.size(); i2++) {
                if (isHotelRoom(list.get(i2))) {
                    return i2;
                }
            }
            return -1;
        }
        return -1;
    }

    private static boolean preferredHotelMatch(String str, String str2) {
        String normalize = normalize(str);
        String normalize2 = normalize(str2);
        if (normalize2.isEmpty()) {
            return false;
        }
        if (normalize.contains(normalize2)) {
            return true;
        }
        if (normalize2.contains("twin")) {
            return normalize.contains("twin");
        }
        if (normalize2.contains("king")) {
            return normalize.contains("king");
        }
        if (normalize2.contains("ocean")) {
            return normalize.contains("ocean") || normalize.contains("sea view") || normalize.contains("huong bien");
        }
        if (normalize2.contains("garden")) {
            return normalize.contains("garden") || normalize.contains("huong vuon");
        }
        return false;
    }

    static <N> int countInGroup(N n, Tree<N> tree, String str, String str2) {
        if (n == null) {
            return -1;
        }
        if (hasId(tree.id(n), str) && tree.visible(n)) {
            return findCount(n, tree, str2);
        }
        for (int i = 0; i < tree.childCount(n); i++) {
            int countInGroup = countInGroup(tree.child(n, i), tree, str, str2);
            if (countInGroup >= 0) {
                return countInGroup;
            }
        }
        return -1;
    }

    private static <N> int findCount(N n, Tree<N> tree, String str) {
        if (n == null || !tree.visible(n)) {
            return -1;
        }
        if (str == null || hasId(tree.id(n), str)) {
            String trim = tree.text(n).trim();
            if (trim.matches("[0-9]+")) {
                try {
                    return Integer.parseInt(trim);
                } catch (NumberFormatException e) {
                    return -1;
                }
            }
        }
        for (int i = 0; i < tree.childCount(n); i++) {
            int findCount = findCount(tree.child(n, i), tree, str);
            if (findCount >= 0) {
                return findCount;
            }
        }
        return -1;
    }

    static <N> N findContract(N n, Tree<N> tree, String str, int i) {
        return (N) findContract(n, tree, str, i, 0);
    }

    private static <N> N findContract(N n, Tree<N> tree, String str, int i, int i2) {
        if (n == null) {
            return null;
        }
        int i3 = 0;
        while (true) {
            if (i3 >= tree.childCount(n)) {
                break;
            }
            N child = tree.child(n, i3);
            if (child == null || !hasId(tree.id(child), "tvCurrentYear")) {
                i3++;
            } else {
                Matcher matcher = Pattern.compile("20\\d{2}").matcher(tree.text(child));
                i2 = matcher.find() ? Integer.parseInt(matcher.group()) : 0;
                break;
            }
        }
        if (hasId(tree.id(n), "clPaymentType") && tree.visible(n) && contractMatches(findText(n, tree, "tvPaymentType"), str, i2, i)) {
            return n;
        }
        for (int i4 = 0; i4 < tree.childCount(n); i4++) {
            N n2 = (N) findContract(tree.child(n, i4), tree, str, i, i2);
            if (n2 != null) {
                return n2;
            }
        }
        return null;
    }

    private static boolean hasId(String str, String str2) {
        return str != null && (str.equals(str2) || str.endsWith(new StringBuilder().append("/").append(str2).toString()));
    }

    private static <N> String findText(N n, Tree<N> tree, String str) {
        if (n == null) {
            return "";
        }
        if (hasId(tree.id(n), str)) {
            return tree.text(n);
        }
        for (int i = 0; i < tree.childCount(n); i++) {
            String findText = findText(tree.child(n, i), tree, str);
            if (!findText.isEmpty()) {
                return findText;
            }
        }
        return "";
    }

    static String normalize(String str) {
        if (str == null) {
            return "";
        }
        return Normalizer.normalize(str, Normalizer.Form.NFD).replaceAll("\\p{M}+", "").replace((char) 273, 'd').replace((char) 272, 'D').toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9]+", " ").trim();
    }

    static boolean sameHotel(String str, String str2) {
        String normalize = normalize(str2);
        return !normalize.isEmpty() && normalize.equals(normalize(str));
    }

    static boolean contractMatches(String str, String str2, int i, int i2) {
        String normalize = normalize(str2);
        return !normalize.isEmpty() && normalize.equals(normalize(str)) && i == i2;
    }

    static int monthIndex(String str) {
        Matcher matcher = Pattern.compile("(?:thang|thg|th)\\s*(\\d{1,2})\\D+(\\d{4}|\\d{2})(?!\\d)").matcher(normalize(str));
        if (!matcher.find()) {
            return -1;
        }
        int parseInt = Integer.parseInt(matcher.group(1));
        int parseInt2 = Integer.parseInt(matcher.group(2));
        if (parseInt2 < 100) {
            parseInt2 += 2000;
        }
        if (parseInt < 1 || parseInt > 12) {
            return -1;
        }
        return ((parseInt2 * 12) + parseInt) - 1;
    }

    static boolean dateMatches(String str, String str2, LocalDate localDate) {
        try {
            if (Integer.parseInt(str.trim()) == localDate.getDayOfMonth()) {
                return monthIndex(str2) == ((localDate.getYear() * 12) + localDate.getMonthValue()) - 1;
            }
            return false;
        } catch (RuntimeException e) {
            return false;
        }
    }

    static LocalDate checkOut(LocalDate localDate) {
        return localDate.plusDays(1L);
    }
}
