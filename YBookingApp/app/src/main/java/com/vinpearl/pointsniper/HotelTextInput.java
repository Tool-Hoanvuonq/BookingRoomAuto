package com.vinpearl.pointsniper;

import com.vinpearl.pointsniper.HotelTextInput;
import java.util.function.IntConsumer;

/* loaded from: classes.dex */
final class HotelTextInput {

    interface Editor {
        void commit(String str);

        void selectAll(int i);
    }

    HotelTextInput() {
    }

    static void type(String str, String str2, final Editor editor) {
        editor.selectAll(str.length());
        str2.codePoints().forEach(new IntConsumer() { // from class: com.vinpearl.pointsniper.HotelTextInput$$ExternalSyntheticLambda0
            @Override // java.util.function.IntConsumer
            public final void accept(int i) {
                editor.commit(new String(Character.toChars(i)));
            }
        });
    }
}
