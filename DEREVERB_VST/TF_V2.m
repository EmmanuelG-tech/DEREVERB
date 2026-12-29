x=linspace(0,2*pi,200);
a=sin(20*x);
A=fftshift(fft(a));
plot(x,a);
plot(log(x),A);
%t=linspace(0,2,1000);
%sigma=190
%m=0

%f=exp(-(t-m).^2/(2*sigma*sigma))/sqrt(2*pi()*sigma*sigma);
%plot(t,f);

