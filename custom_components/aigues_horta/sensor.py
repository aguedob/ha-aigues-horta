"""Portal water readings."""
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import UnitOfVolume
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([WaterSensor(coordinator, entry, "reading"), WaterSensor(coordinator, entry, "daily"), InvoiceSensor(coordinator, entry, "amount"), InvoiceSensor(coordinator, entry, "status")])

class WaterSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = UnitOfVolume.CUBIC_METERS
    _attr_device_class = SensorDeviceClass.WATER

    def __init__(self, coordinator, entry, kind):
        super().__init__(coordinator)
        self.kind = kind
        self._attr_unique_id = f"{entry.unique_id}_{kind}"
        self._attr_name = "Lectura del contador" if kind == "reading" else "Último consumo diario"
        self._attr_state_class = SensorStateClass.TOTAL_INCREASING if kind == "reading" else None
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.unique_id)}, name="Aigües de l'Horta", configuration_url="https://www.aigueshorta.es/group/aigues-de-l-horta/mis-consumos")

    @property
    def native_value(self):
        return self.coordinator.data[self.kind]

    @property
    def extra_state_attributes(self):
        return {"fecha_lectura": self.coordinator.data["date"], "lectura_estimada": self.coordinator.data["estimated"]}

class InvoiceSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, kind):
        super().__init__(coordinator)
        self.kind = kind
        self._attr_unique_id = f"{entry.unique_id}_invoice_{kind}"
        self._attr_name = "Importe última factura" if kind == "amount" else "Estado última factura"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.unique_id)}, name="Aigües de l'Horta", configuration_url="https://www.aigueshorta.es/group/aigues-de-l-horta/mis-facturas")
        if kind == "amount":
            self._attr_native_unit_of_measurement = "EUR"
            self._attr_device_class = SensorDeviceClass.MONETARY

    @property
    def available(self):
        return super().available and self.coordinator.data.get("invoices") is not None

    @property
    def native_value(self):
        invoices = self.coordinator.data.get("invoices") or []
        if not invoices:
            return None
        return invoices[0]["importe" if self.kind == "amount" else "estado"]

    @property
    def extra_state_attributes(self):
        invoices = self.coordinator.data.get("invoices") or []
        if not invoices:
            return {}
        if self.kind == "amount":
            return {**invoices[0], "facturas_recientes": invoices}
        return {"fecha_emision": invoices[0]["fecha_emision"]}
