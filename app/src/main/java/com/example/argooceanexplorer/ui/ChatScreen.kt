package com.example.argooceanexplorer.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Send
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavController
import com.example.argooceanexplorer.data.model.ChatMessage
import com.example.argooceanexplorer.data.model.ChatRole
import com.example.argooceanexplorer.data.repo.ChatRepository
import com.example.argooceanexplorer.ui.chat.ChatViewModel
import com.example.argooceanexplorer.ui.chat.ChatViewModelFactory
import com.example.argooceanexplorer.ui.components.GradientBackground
import com.example.argooceanexplorer.ui.theme.OceanBlack
import com.example.argooceanexplorer.ui.theme.OceanDark
import com.example.argooceanexplorer.ui.theme.OceanTextPrimary
import com.example.argooceanexplorer.ui.theme.OceanTextSecondary

@Composable
fun ChatScreen(navController: NavController, repository: ChatRepository) {
    val viewModel: ChatViewModel = viewModel(
        factory = ChatViewModelFactory(repository)
    )
    val messages by viewModel.messages.collectAsState()
    val isLoading by viewModel.isLoading.collectAsState()
    val errorMessage by viewModel.errorMessage.collectAsState()
    val listState = rememberLazyListState()

    // Scroll to bottom when messages change
    LaunchedEffect(messages.size) {
        if (messages.isNotEmpty()) {
            listState.animateScrollToItem(messages.size - 1)
        }
    }

    GradientBackground {
        Column(modifier = Modifier.fillMaxSize()) {
            // Header
            Column(modifier = Modifier.padding(16.dp)) {
                Text(
                    text = "AI Assistant",
                    style = MaterialTheme.typography.headlineMedium,
                    color = OceanTextPrimary,
                    fontWeight = FontWeight.Bold
                )
                Text(
                    text = "Ask about ARGO float data, ocean conditions, and more.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = OceanTextSecondary
                )
            }

            // Suggested Questions
            if (messages.isEmpty()) {
                SuggestedQuestionsRow { query ->
                    viewModel.sendUserMessage(query)
                }
            }

            // Message List
            LazyColumn(
                state = listState,
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp),
                contentPadding = PaddingValues(vertical = 16.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                items(messages) { message ->
                    MessageBubble(message)
                }
                
                if (isLoading) {
                    item {
                        AssistantTypingIndicator()
                    }
                }
            }

            // Error Message
            if (errorMessage != null) {
                Text(
                    text = errorMessage ?: "",
                    color = MaterialTheme.colorScheme.error,
                    modifier = Modifier.padding(horizontal = 16.dp)
                )
            }

            // Input Bar
            MessageInputBar(isLoading = isLoading) { text ->
                viewModel.sendUserMessage(text)
            }
        }
    }
}

@Composable
fun SuggestedQuestionsRow(onQuestionClick: (String) -> Unit) {
    val suggestions = listOf(
        "Show me temperature data for the Pacific Ocean",
        "Find ARGO floats near the equator",
        "Analyze pH levels in the Southern Ocean",
        "Compare ocean temperatures from last month"
    )

    LazyRow(
        contentPadding = PaddingValues(horizontal = 16.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        modifier = Modifier.padding(bottom = 8.dp)
    ) {
        items(suggestions) { question ->
            Surface(
                onClick = { onQuestionClick(question) },
                shape = RoundedCornerShape(16.dp),
                color = Color(0x33FFFFFF), // Semi-transparent white
                modifier = Modifier.height(40.dp)
            ) {
                Box(contentAlignment = Alignment.Center, modifier = Modifier.padding(horizontal = 16.dp)) {
                    Text(text = question, color = OceanTextPrimary, fontSize = 13.sp)
                }
            }
        }
    }
}

@Composable
fun MessageBubble(message: ChatMessage) {
    val isUser = message.role == ChatRole.USER
    val alignment = if (isUser) Alignment.CenterEnd else Alignment.CenterStart
    val backgroundColor = if (isUser) MaterialTheme.colorScheme.primary else Color(0xFF1E2A38) // User accent, Assistant dark grey
    val textColor = if (isUser) MaterialTheme.colorScheme.onPrimary else OceanTextPrimary
    val shape = if (isUser) RoundedCornerShape(16.dp, 16.dp, 2.dp, 16.dp) else RoundedCornerShape(16.dp, 16.dp, 16.dp, 2.dp)

    Box(modifier = Modifier.fillMaxWidth()) {
        Surface(
            color = backgroundColor,
            shape = shape,
            modifier = Modifier
                .align(alignment)
                .widthIn(max = 280.dp)
        ) {
            Text(
                text = message.text,
                color = textColor,
                modifier = Modifier.padding(12.dp),
                fontSize = 15.sp
            )
        }
    }
}

@Composable
fun AssistantTypingIndicator() {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        modifier = Modifier.padding(start = 16.dp, top = 8.dp)
    ) {
         CircularProgressIndicator(
            modifier = Modifier.size(20.dp),
            strokeWidth = 2.dp,
            color = OceanTextSecondary
        )
        Spacer(modifier = Modifier.width(8.dp))
        Text("AI is thinking...", color = OceanTextSecondary, fontSize = 12.sp)
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MessageInputBar(isLoading: Boolean, onSend: (String) -> Unit) {
    var text by remember { mutableStateOf("") }

    Surface(
        color = OceanBlack,
        tonalElevation = 4.dp
    ) {
        Row(
            modifier = Modifier
                .padding(16.dp)
                .navigationBarsPadding(), // Handle safe area
            verticalAlignment = Alignment.CenterVertically
        ) {
            OutlinedTextField(
                value = text,
                onValueChange = { text = it },
                placeholder = { Text("Ask a question...", color = OceanTextSecondary) },
                modifier = Modifier.weight(1f),
                shape = RoundedCornerShape(24.dp),
                singleLine = true,
                // Use OutlinedTextFieldDefaults.colors
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = MaterialTheme.colorScheme.primary,
                    unfocusedBorderColor = Color.Gray,

                    // 'containerColor' is split into focused/unfocused in the new API
                    focusedContainerColor = OceanDark,
                    unfocusedContainerColor = OceanDark,

                    cursorColor = OceanTextPrimary,
                    focusedTextColor = OceanTextPrimary,
                    unfocusedTextColor = OceanTextPrimary
                )
            )
            Spacer(modifier = Modifier.width(8.dp))
            
            FloatingActionButton(
                onClick = {
                    if (text.isNotBlank() && !isLoading) {
                        onSend(text)
                        text = ""
                    }
                },
                containerColor = MaterialTheme.colorScheme.primary,
                contentColor = MaterialTheme.colorScheme.onPrimary,
                shape = CircleShape,
                modifier = Modifier.size(50.dp)
            ) {
                if (isLoading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(24.dp),
                        color = MaterialTheme.colorScheme.onPrimary,
                        strokeWidth = 2.dp
                    )
                } else {
                    Icon(imageVector = Icons.Default.Send, contentDescription = "Send")
                }
            }
        }
    }
}
