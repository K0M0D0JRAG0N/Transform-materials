#include <stdlib.h>
#include "df.h"

// Khoi tao mang trang thai Direct Form II
int df2_state_init(DF2State *state, int K){
    if (state == NULL || K < 0) { // cau truc khong hop le hoac so luong thanh ghi khong hop le
        return -1;
    }

    state->K = K; // luu so luong thanh ghi trang thai vao state

    if (K > 0){
        state->w = calloc(K, sizeof(double)); // tao mang co K phan tu, moi phan tu co 8 byte

        if (state->w == NULL) {  // neu khong cap phat duoc  
            state->K = 0;
            return -1;
        }
    } else { // K=0 thi cung khong can cap phat 
        state->w = NULL;
    }

    return 0;
}

// Reset trang thai w Direct Form II
void df2_state_reset(DF2State *state){
    if (state == NULL){ // cau truc khong hop le thi ket thuc luon
        return;
    }

    for (int i = 0; i < state->K; i++) { // lan luot gan 0 coh tung phan tu w[i]
        state->w[i] = 0.0;
    }
}


// Giai phong bo nho trang thai 
void df2_state_free(DF2State *state){
    if (state == NULL) { 
        return;
    }

    free(state->w); // thu hoi vung nho calloc() cap phat
    state->w = NULL;
    state->K = 0;
}


// Xu ly mot mau theo Direct Form II
int df2_process_sample(const Filter *filter, DF2State *state, double x, double *y){
    if (filter == NULL || state == NULL || y == NULL || state->K != filter->K || (state->K > 0 && state->w == NULL))
    // state->K != filter->K - so thanh ghi khop voi cau hinh bo loc, (state->K > 0 && state->w == NULL) - chua cap phat bo nho
    {
        return -1;
    }

    // Buoc 1: Tinh trang thai moi w(n)
    double w_new = x;
    for (int k = 1; k <= filter->M; k++) { // vi M duoc khai bao trong filter
        w_new -= filter->a[k] * state->w[k - 1]; // wn = x - a1.w1 - a2.w2 - ... - aM.wM
    }

    // Buoc 2: Tinh dau ra y(n)
    double output = filter->b[0] * w_new;
    for (int k = 1; k <= filter->L; k++){
        output += filter->b[k] * state->w[k - 1]; // y = b0.w0 + b1.w1 + ... + bL.wL
    }

    // Buoc 3: Cap nhat cac trang thai
    for (int i = state->K - 1; i >= 1; i--){ 
        state->w[i] = state->w[i - 1]; // wn = w(n-1), w1 = w0
    }

    if (state->K > 0){
        state->w[0] = w_new; // luu gia tri w0 dung de tinh x sau
    }

    *y = output;

    return 0;
}