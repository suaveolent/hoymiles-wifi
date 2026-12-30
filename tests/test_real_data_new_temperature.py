"""Verify inverter temperatures below 0 °C are decoded as negative values."""

import unittest
from unittest.mock import AsyncMock

from hoymiles_wifi.dtu import DTU
from hoymiles_wifi.protobuf import RealDataNew_pb2


def _response(sgs, tgs=(), rsd=()):
    """Build a real data response as the DTU puts it on the wire."""
    response = RealDataNew_pb2.RealDataNewReqDTO(ap=1, cp=0)
    for temperature in sgs:
        response.sgs_data.add(serial_number=0x114612345678, temperature=temperature)
    for temperature in tgs:
        response.tgs_data.add(serial_number=0x136012345678, temperature=temperature)
    for temperature in rsd:
        response.rsd_data.add(serial_number=0x140112345678, temperature=temperature)
    return RealDataNew_pb2.RealDataNewReqDTO.FromString(response.SerializeToString())


class RealDataNewTemperatureTests(unittest.IsolatedAsyncioTestCase):
    """The DTU sends temperatures as 16-bit two's complement in tenths of °C."""

    async def test_negative_temperatures(self):
        """Values from 0x8000 to 0xFFFF are below 0 °C, not above 3276.7 °C."""
        dtu = DTU("unused")
        dtu.async_send_request = AsyncMock(
            return_value=_response(
                sgs=[65510, 65535, 253, 0],
                tgs=[65436],
                rsd=[65526],
            )
        )

        data = await dtu.async_get_real_data_new()

        self.assertEqual(
            [inverter.temperature for inverter in data.sgs_data], [-26, -1, 253, 0]
        )
        self.assertEqual([inverter.temperature for inverter in data.tgs_data], [-100])
        self.assertEqual([device.temperature for device in data.rsd_data], [-10])

    async def test_signed_temperature_unchanged(self):
        """A temperature that already arrives as a negative int32 stays as it is."""
        dtu = DTU("unused")
        dtu.async_send_request = AsyncMock(return_value=_response(sgs=[-26, 32767]))

        data = await dtu.async_get_real_data_new()

        self.assertEqual(
            [inverter.temperature for inverter in data.sgs_data], [-26, 32767]
        )


if __name__ == "__main__":
    unittest.main()
