#ifndef DF_H
#define DF_H

#include "filter.h"
// Khai bao cau truc trang thai Direct Form II
typedef struct { 
    int K; // so phan tu mang w
    double *w; // dia chi mang luu tru cac gia tri trang thai w
} DF2State;

// Khai bao nguyen mau ham Direct Form II
int df2_state_init(DF2State *state, int K);  // ham khoi tao mang trang thai w
void df2_state_reset(DF2State *state); // ham reset trang thai w
void df2_state_free(DF2State *state); // giai phong vung nho
int df2_process_sample(const Filter *filter, DF2State *state, double x, double *y); // ham xu ly mau theo DF

#endif