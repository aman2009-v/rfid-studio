#include <SPI.h>
#include <MFRC522.h>

#define SS_PIN        27
#define RST_PIN       21
#define SCK_PIN       18
#define MISO_PIN      19
#define MOSI_PIN      23

#define DATA_BLOCK    4
#define TRAILER_BLOCK 7

MFRC522 rfid(SS_PIN, RST_PIN);
MFRC522::MIFARE_Key key;

String incomingCommand;

void setup() {
  Serial.begin(115200);
  delay(800);

  SPI.begin(SCK_PIN, MISO_PIN, MOSI_PIN, SS_PIN);
  rfid.PCD_Init();
  delay(100);

  for (byte i = 0; i < 6; i++) {
    key.keyByte[i] = 0xFF;
  }

  Serial.println("READY");
}

void loop() {
  if (!Serial.available()) {
    return;
  }

  incomingCommand = Serial.readStringUntil('\n');
  incomingCommand.trim();

  if (incomingCommand == "PING") {
    Serial.println("PONG");
  }
  else if (incomingCommand == "READ") {
    readCardText();
  }
  else if (incomingCommand == "UID") {
    readCardUID();
  }
  else if (incomingCommand.startsWith("WRITE:")) {
    writeCardText(incomingCommand.substring(6));
  }
  else {
    Serial.println("ERROR:UNKNOWN_COMMAND");
  }
}

bool waitForCard(unsigned long timeoutMs = 15000) {
  Serial.println("PLACE_CARD");

  unsigned long started = millis();

  while (millis() - started < timeoutMs) {
    if (rfid.PICC_IsNewCardPresent() && rfid.PICC_ReadCardSerial()) {
      return true;
    }
    delay(40);
  }

  Serial.println("ERROR:CARD_TIMEOUT");
  return false;
}

bool isMifareClassic() {
  MFRC522::PICC_Type type = rfid.PICC_GetType(rfid.uid.sak);

  return type == MFRC522::PICC_TYPE_MIFARE_MINI ||
         type == MFRC522::PICC_TYPE_MIFARE_1K ||
         type == MFRC522::PICC_TYPE_MIFARE_4K;
}

bool authenticateBlock() {
  MFRC522::StatusCode status =
    (MFRC522::StatusCode)rfid.PCD_Authenticate(
      MFRC522::PICC_CMD_MF_AUTH_KEY_A,
      TRAILER_BLOCK,
      &key,
      &(rfid.uid)
    );

  if (status != MFRC522::STATUS_OK) {
    Serial.print("ERROR:AUTHENTICATION:");
    Serial.println(rfid.GetStatusCodeName(status));
    return false;
  }

  return true;
}

void writeCardText(String text) {
  text.trim();

  if (text.length() == 0) {
    Serial.println("ERROR:EMPTY_TEXT");
    return;
  }

  if (text.length() > 16) {
    Serial.println("ERROR:TEXT_TOO_LONG");
    return;
  }

  if (!waitForCard()) {
    return;
  }

  if (!isMifareClassic()) {
    Serial.println("ERROR:NOT_MIFARE_CLASSIC");
    finishCard();
    return;
  }

  if (!authenticateBlock()) {
    finishCard();
    return;
  }

  byte data[16];

  for (byte i = 0; i < 16; i++) {
    data[i] = ' ';
  }

  for (unsigned int i = 0; i < text.length(); i++) {
    data[i] = (byte)text[i];
  }

  MFRC522::StatusCode status =
    (MFRC522::StatusCode)rfid.MIFARE_Write(
      DATA_BLOCK,
      data,
      16
    );

  if (status != MFRC522::STATUS_OK) {
    Serial.print("ERROR:WRITE:");
    Serial.println(rfid.GetStatusCodeName(status));
    finishCard();
    return;
  }

  delay(100);

  byte verifyBuffer[18];
  byte verifySize = sizeof(verifyBuffer);

  status =
    (MFRC522::StatusCode)rfid.MIFARE_Read(
      DATA_BLOCK,
      verifyBuffer,
      &verifySize
    );

  if (status != MFRC522::STATUS_OK) {
    Serial.print("ERROR:VERIFY_READ:");
    Serial.println(rfid.GetStatusCodeName(status));
    finishCard();
    return;
  }

  bool matches = true;

  for (byte i = 0; i < 16; i++) {
    if (verifyBuffer[i] != data[i]) {
      matches = false;
      break;
    }
  }

  if (matches) {
    Serial.println("WRITE_SUCCESS");
  } else {
    Serial.println("ERROR:VERIFY_FAILED");
  }

  finishCard();
  Serial.println("REMOVE_CARD");
}

void readCardText() {
  if (!waitForCard()) {
    return;
  }

  if (!isMifareClassic()) {
    Serial.println("ERROR:NOT_MIFARE_CLASSIC");
    finishCard();
    return;
  }

  if (!authenticateBlock()) {
    finishCard();
    return;
  }

  byte buffer[18];
  byte size = sizeof(buffer);

  MFRC522::StatusCode status =
    (MFRC522::StatusCode)rfid.MIFARE_Read(
      DATA_BLOCK,
      buffer,
      &size
    );

  if (status != MFRC522::STATUS_OK) {
    Serial.print("ERROR:READ:");
    Serial.println(rfid.GetStatusCodeName(status));
    finishCard();
    return;
  }

  String text = "";

  for (byte i = 0; i < 16; i++) {
    char c = (char)buffer[i];

    if (c >= 32 && c <= 126) {
      text += c;
    }
  }

  text.trim();

  Serial.print("DATA:");
  Serial.println(text);

  finishCard();
  Serial.println("REMOVE_CARD");
}

void readCardUID() {
  if (!waitForCard()) {
    return;
  }

  Serial.print("UID:");

  for (byte i = 0; i < rfid.uid.size; i++) {
    if (rfid.uid.uidByte[i] < 0x10) {
      Serial.print("0");
    }

    Serial.print(rfid.uid.uidByte[i], HEX);

    if (i < rfid.uid.size - 1) {
      Serial.print(" ");
    }
  }

  Serial.println();

  finishCard();
  Serial.println("REMOVE_CARD");
}

void finishCard() {
  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();
  delay(350);
}