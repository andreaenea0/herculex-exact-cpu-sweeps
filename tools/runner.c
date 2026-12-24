#define _GNU_SOURCE
#include <sys/types.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
static double t(void){struct timespec x;clock_gettime(CLOCK_MONOTONIC,&x);return x.tv_sec+x.tv_nsec*1e-9;}
int main(int argc,char**argv){if(argc<3)return 2;double s=t();pid_t p=fork();if(!p){execv(argv[2],&argv[2]);perror("exec");_exit(127);}if(p<0)return 3;int st=0;struct rusage u;if(wait4(p,&st,0,&u)<0)return 4;FILE *f=fopen(argv[1],"w");if(!f)return 5;fprintf(f,"%.9f %.9f %.9f %ld\n",t()-s,u.ru_utime.tv_sec+u.ru_utime.tv_usec*1e-6,u.ru_stime.tv_sec+u.ru_stime.tv_usec*1e-6,u.ru_maxrss);fclose(f);return WIFEXITED(st)?WEXITSTATUS(st):1;}
