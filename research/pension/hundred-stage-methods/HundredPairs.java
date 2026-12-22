package com.habittracker.ui.lotto;

import java.util.Arrays;
import java.util.List;

/** Inverted candidate index for the 15 positional digit pairs of a six-digit number. */
final class HundredPairs {
    static final int COUNT = 15;
    static final int CATEGORIES = COUNT*100;
    final int[][] keys;
    final int[][] members;

    static void encode(String n, int[] result) {
        int p = 0;
        for (int left = 0; left < 5; left++) {
            int a = n.charAt(left)-'0';
            for (int right = left+1; right < 6; right++) {
                result[p] = 100*p+10*a+n.charAt(right)-'0';
                p++;
            }
        }
    }

    HundredPairs(List<PensionLotteryGeneratedNumber> candidates) {
        keys = new int[candidates.size()][COUNT];
        members = new int[CATEGORIES][];
        int[] count = new int[CATEGORIES];
        for (int i = 0; i < keys.length; i++) {
            encode(candidates.get(i).getWinningNumber(), keys[i]);
            for (int key : keys[i]) count[key]++;
        }
        for (int k = 0; k < CATEGORIES; k++) {
            if (count[k] != 0) members[k] = new int[count[k]];
        }
        Arrays.fill(count, 0);
        for (int i = 0; i < keys.length; i++) {
            for (int key : keys[i]) members[key][count[key]++] = i;
        }
    }
}
