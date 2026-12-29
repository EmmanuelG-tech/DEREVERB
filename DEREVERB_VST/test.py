import pyfftw
import numpy
a = pyfftw.empty_aligned(128, dtype='complex128', n=16)
a[:] = numpy.random.randn(128) + 1j*numpy.random.randn(128)
b = pyfftw.interfaces.numpy_fft.fft(a)
c = numpy.fft.fft(a)
numpy.allclose(b, c)
True