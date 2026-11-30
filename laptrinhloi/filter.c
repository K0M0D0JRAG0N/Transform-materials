#include <stddef.h>
#include "filter.h"

// Ham khoi tao bo loc
int filter_init(Filter *filter, int L, int M, const double *b_input, const double *a_input){
    // Kiem tra dau vao
    if (filter == NULL || b_input == NULL || a_input == NULL) {
        return -1;
    }

    if (L < 0 || M < 0 || a_input[0] != 1.0) { // a0 = 1 de chuan hoa cac phuong trinh sai phan trongn df2 và tf
        return -1;
    }

    // Xac dinh so thanh ghi trang thai
    int K = (L > M) ? L : M; // K = max(L,M)

    // Luu thong tin vao Filter
    filter->L = L;
    filter->M = M;
    filter->K = K;
    filter->b = b_input;
    filter->a = a_input;

    return 0;
}


// Ham reset bo loc
void filter_reset(Filter *filter)
{
    if (filter == NULL) { // filter co cau truc hop le khong
        return;
    }

    filter->b = NULL;
    filter->a = NULL;

    filter->L = 0;
    filter->M = 0;
    filter->K = 0;
}
