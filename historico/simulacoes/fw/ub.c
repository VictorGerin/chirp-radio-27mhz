#include "radio.h"
#include <stdio.h>
static radio_t r; int main(void){uint16_t b[640];pacote_t p;int n=0;size_t k;radio_inicia(&r);while((k=fread(b,2,640,stdin))>=8){radio_adc(&r,b,(int)k);for(int i=0;i<6;i++)n+=radio_processa(&r,&p);}printf("pacotes %d\n",n);}
