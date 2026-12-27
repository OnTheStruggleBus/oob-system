# Third-party software of the OOB TX host

License texts and notices for what the
[install steps](../../../docs/runbook/oob-tx-host-service.md#install) add to
the host (ADR-004 §2). Oob ships none of these programs; the operator
installs them from the sources below, under their own licenses. The versions
are the ones the runbook was tested with.

| Component | Exact source | Files here |
| --- | --- | --- |
| GNU Radio 3.10.12.0-1 | [snapshot.debian.org](https://snapshot.debian.org/package/gnuradio/3.10.12.0-1/) | `gnuradio.copyright` |
| SoapySDR 0.8.1-5 | [snapshot.debian.org](https://snapshot.debian.org/package/soapysdr/0.8.1-5/) | `soapysdr.copyright` |
| SoapyHackRF 0.3.4-2 | [snapshot.debian.org](https://snapshot.debian.org/package/soapyhackrf/0.3.4-2/) | `soapyhackrf.copyright` |
| HackRF 2024.02.1-3 | [snapshot.debian.org](https://snapshot.debian.org/package/hackrf/2024.02.1-3/) | `hackrf.copyright` |
| libiio 0.26-2 | [snapshot.debian.org](https://snapshot.debian.org/package/libiio/0.26-2/) | `libiio.copyright` |
| libad9361-iio 0.3-2 | [snapshot.debian.org](https://snapshot.debian.org/package/libad9361-iio/0.3-2/) | `libad9361-iio.copyright` |
| usbutils 1:018-2 | [snapshot.debian.org](https://snapshot.debian.org/package/usbutils/1:018-2/) | `usbutils.copyright` |
| psmisc 23.7-2 | [snapshot.debian.org](https://snapshot.debian.org/package/psmisc/23.7-2/) | `psmisc.copyright` |
| SoapyPlutoSDR 0.2.4 | [commit 0046115838a3c024e5f5869701c45a8d85060d6e](https://github.com/pothosware/SoapyPlutoSDR/tree/0046115838a3c024e5f5869701c45a8d85060d6e) | `soapyplutosdr.LICENSE`, `soapyplutosdr.copyright` |

The `*.copyright` files are unedited copies: Debian's from
`/usr/share/doc/<package>/copyright`, SoapyPlutoSDR's from its repository.
They point to license texts under `/usr/share/common-licenses/`, which are
here too: `GPL-2.txt`, `LGPL-2.txt`, `LGPL-3.txt` and `CC0-1.0.txt`. LGPL 2.1
is `soapyplutosdr.LICENSE`, and GPL 3 is Oob's own `LICENSE` at the root of
the repository and of `/opt/oob`.

Everything else `apt` pulls in, the compiler and other build tools included,
carries its notices in `/usr/share/doc/` on the host.
